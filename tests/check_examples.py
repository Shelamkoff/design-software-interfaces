"""Execute or compile the actual Markdown examples, with behavioral controls."""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from functools import cache
from pathlib import Path

from validate import load_examples, require

PHP_HELPERS = r"""
function check(bool $condition, string $message): void
{
    if (!$condition) {
        throw new RuntimeException($message);
    }
}

function rejects(string $expected, callable $action): void
{
    try {
        $action();
    } catch (Throwable $error) {
        check($error instanceof $expected, 'Unexpected error: ' . get_class($error));
        return;
    }
    throw new RuntimeException('Expected ' . $expected);
}
"""

# Each example is compiled/executed as an independent program. Probes extend the
# actual Markdown code; the implementation is never duplicated in this runner.
PHP_CASES = {
    "stock": (80100, "", r"""
$stock = new Stock(5);
$stock->reserve(2);
check($stock->available() === 3, 'Reserve result');
rejects(InvalidArgumentException::class, fn() => $stock->reserve(0));
rejects(DomainException::class, fn() => $stock->reserve(4));
rejects(LogicException::class, fn() => $stock->__construct(-1));
rejects(LogicException::class, fn() => $stock->__construct(10));
check($stock->available() === 3, 'Rejected operation changed state');
rejects(InvalidArgumentException::class, fn() => new Stock(-1));
"""),
    "date-range": (80200, "", r"""
$from = new DateTimeImmutable('2030-01-01T00:00:00+00:00');
$to = new DateTimeImmutable('2030-01-02T00:00:00+00:00');
$range = new DateRange($from, $to);
$from->__construct('2030-02-01T00:00:00+00:00');
$to->__construct('2029-01-01T00:00:00+00:00');
$range->from()->__construct('2031-01-01T00:00:00+00:00');
$range->to()->__construct('2028-01-01T00:00:00+00:00');
check($range->from()->format('Y-m-d') === '2030-01-01', 'Input/output from alias');
check($range->to()->format('Y-m-d') === '2030-01-02', 'Input/output to alias');
check($range->from() < $range->to(), 'Range invariant');
rejects(InvalidArgumentException::class, fn() => new DateRange($from, $to));
rejects(Error::class, fn() => $range->__construct(
    new DateTimeImmutable('2040-01-01'), new DateTimeImmutable('2040-01-02')));
check($range->from()->format('Y-m-d') === '2030-01-01', 'Reinitialization changed state');
"""),
    "leaky-deadline": (80100, "2030-01-03", r"""
check($deadline->dueAt() === $input, 'Expected shared object in negative control');
"""),
    "deadline": (80100, "2030-01-01", r"""
$deadline->dueAt()->__construct('2040-01-01T00:00:00+00:00');
check($deadline->dueAt()->format('Y-m-d') === '2030-01-01', 'Leaked date identity');
check($later->format('Y-m-d') === '2030-01-02', 'Date modification result');
"""),
    "php-copy": (80100, "", r"""
check($stored['label'] === 'Original', 'Scalar value copy');
check($stored['dueAt']->format('Y-m-d') === '2030-01-03', 'Shared date alias');
check($box->dueAt === $clonedBox->dueAt, 'Expected shallow object copy');
check($quantity === 9 && $withReference['quantity'] === 9, 'Explicit reference');
"""),
    "php-hook": (80400, "", r"""
$label = new ItemLabel('A');
check($label instanceof HasLabel && $label->label === 'Item A', 'Virtual get contract');
"""),
    "php-composite": (80100, "", r"""
$reader = new MemoryReader('ABC');
check($reader instanceof Reader && $reader instanceof Seekable, 'Parent roles');
check(!($reader instanceof SeekableReader), 'Derived role is nominal');
check(readFirst($reader) === 'A' && $reader->read(2) === 'BC', 'Read/seek contract');
check($reader->read(1) === '', 'EOF');
rejects(InvalidArgumentException::class, fn() => $reader->seek(4));
rejects(InvalidArgumentException::class, fn() => $reader->read(0));
"""),
    "php-exceptions": (80100, "", r"""
check(readFromDevice(fn() => 'A') === 'A', 'Successful read');
$cause = new DeviceReadFailure('device failure');
try {
    readFromDevice(fn() => throw $cause);
    throw new LogicException('Expected failure');
} catch (ReadFailureInterface $error) {
    check($error instanceof StreamReadFailure, 'Public category');
    check($error->getPrevious() === $cause, 'Preserved cause');
}
rejects(TypeError::class, fn() => readFromDevice(fn() => []));
"""),
    "php-record-parser": (80100, "", r"""
function withSources(string $data, callable $test): void
{
    $test(new StringSource($data));
    $handle = fopen('php://temp', 'w+b');
    try {
        fwrite($handle, $data);
        rewind($handle);
        $test(new StreamSource($handle));
        check(is_resource($handle), 'Borrowed stream closed by consumer');
    } finally {
        fclose($handle);
    }
}

withSources('ABCDE', function (ByteSource $source): void {
    rejects(InvalidArgumentException::class, fn() => $source->read(0));
    check($source->read(2) === 'AB', 'Bounded read');
    check($source->read(9) === 'CDE', 'Partial final read');
    check($source->read(1) === '' && $source->read(1) === '', 'Repeat EOF');
});
$parser = new RecordParser();
check($parser->parse('ABC') === 'ABC', 'Single record');
rejects(InvalidRecord::class, fn() => $parser->parse(''));
rejects(InvalidRecord::class, fn() => $parser->parse('ABCDEFGHI'));
withSources('', fn(ByteSource $s) => check(iterator_to_array($parser->parseRecords($s)) === [], 'Empty sequence'));
withSources("A\nBC\n", fn(ByteSource $s) => check(iterator_to_array($parser->parseRecords($s)) === [1 => 'A', 2 => 'BC'], 'Record order'));
$many = str_repeat("ABCDEFG\n", 31) . "ABCDEF\n" . "ABCDEFGH\n";
withSources($many, fn(ByteSource $s) => check(count(iterator_to_array($parser->parseRecords($s))) === 33, 'Chunk boundary'));
foreach (["A\nB", "A\n\n", "A\nABCDEFGHI\n", "A\nB\r\n"] as $bad) {
    withSources($bad, function (ByteSource $s) use ($parser): void {
        $seen = [];
        try {
            foreach ($parser->parseRecords($s) as $record) {
                $seen[] = $record;
            }
            throw new LogicException('Expected malformed record');
        } catch (InvalidRecord $error) {
            check($seen === ['A'] && $error->recordNumber === 2, 'Partial result and failure position');
        }
    });
}
$failedSource = new class implements ByteSource {
    public int $calls = 0;
    public function read(int $maxBytes): string
    {
        ++$this->calls;
        throw new StreamReadFailure('failure');
    }
};
$sequence = $parser->parseRecords($failedSource);
check($failedSource->calls === 0, 'No eager read');
rejects(ReadFailure::class, fn() => iterator_to_array($sequence));
check($failedSource->calls === 1, 'Deferred I/O failure');
$handle = fopen('php://temp', 'w+b');
try {
    fwrite($handle, "A\nB\n");
    rewind($handle);
    $source = new StreamSource($handle);
    foreach ($parser->parseRecords($source) as $record) {
        check($record === 'A', 'First record');
        break;
    }
    check(is_resource($handle), 'Early termination preserves borrowed handle');
} finally {
    fclose($handle);
}
rejects(ReadFailure::class, fn() => $source->read(1));
"""),
    "php85-wither": (80500, "", r"""
$original = new RetryBudget(2);
$copy = $original->withAttempts(3);
check($copy !== $original && $copy->attempts() === 3, 'Wither result');
check($original->attempts() === 2, 'Original was changed');
rejects(InvalidArgumentException::class, fn() => $original->withAttempts(0));
rejects(Error::class, fn() => clone($original, ['attempts' => 0]));
check($original->attempts() === 2, 'Rejected override changed original');
"""),
}
TS_CASES = {"ts-options": None, "ts-readonly": "9\n", "ts-variance": "", "ts-writable-alias": ""}
EXPECTED = {**{key: "php" for key in PHP_CASES},
            **{key: "ts" for key in TS_CASES},
            "js-buffers": "javascript", "kotlin-snapshot": "kotlin",
            "kotlin-copy-invariant": "kotlin"}


class MissingTool(RuntimeError):
    pass


def executable(name: str) -> str:
    path = shutil.which(name)
    if not path:
        raise MissingTool(f"{name} not installed")
    return path


def checked_process(*args: str, timeout: int = 60,
                    clean_stderr: bool = False) -> subprocess.CompletedProcess[str]:
    proc = subprocess.run(args, text=True, capture_output=True, timeout=timeout)
    if proc.returncode != 0:
        raise RuntimeError(f"Command failed ({proc.returncode}): {args}\n"
                           f"{proc.stdout}\n{proc.stderr}")
    if clean_stderr and proc.stderr.strip():
        raise RuntimeError(f"Unexpected stderr: {args}\n{proc.stderr}")
    return proc


def run(*args: str, timeout: int = 60, clean_stderr: bool = False) -> str:
    proc = checked_process(*args, timeout=timeout, clean_stderr=clean_stderr)
    if proc.stderr:
        print(proc.stderr, file=sys.stderr, end="" if proc.stderr.endswith("\n") else "\n")
    return proc.stdout


def supported_version(name: str, version: tuple[int, int]) -> bool:
    major, minor = version
    if name == "node":
        return major >= 22
    if name == "tsc":
        return major in (5, 6)
    if name == "kotlinc":
        return (major == 1 and minor >= 9) or major == 2
    raise ValueError(f"No version policy for {name}")


@cache
def versioned_tool(name: str) -> str:
    path = executable(name)
    flag = "-version" if name == "kotlinc" else "--version"
    proc = checked_process(path, flag)
    output = (proc.stdout + "\n" + proc.stderr).strip()
    patterns = {"node": r"(?m)^v(\d+)\.(\d+)\.",
                "tsc": r"(?m)^Version (\d+)\.(\d+)\.",
                "kotlinc": r"kotlinc-jvm (\d+)\.(\d+)\."}
    match = re.search(patterns[name], output)
    if match is None:
        raise RuntimeError(f"Cannot determine {name} version: {output}")
    version = (int(match.group(1)), int(match.group(2)))
    if not supported_version(name, version):
        raise MissingTool(f"Unsupported {name} version: {output}")
    print(f"TOOL {name}: {output}", flush=True)
    return path


def verify(key: str, language: str, code: str, directory: Path) -> None:
    if language == "php":
        php = executable("php")
        minimum, expected, probe = PHP_CASES[key]
        version = int(run(php, "-r", "echo PHP_VERSION_ID;"))
        if version < minimum:
            raise MissingTool(f"PHP_VERSION_ID {version} < {minimum}")
        path = directory / "example.php"
        path.write_text(code + "\n" + PHP_HELPERS + probe, encoding="utf-8")
        run(php, "-l", str(path), clean_stderr=True)
        output = run(php, "-d", "display_errors=stderr", "-d", "error_reporting=-1", str(path), clean_stderr=True)
        require(output == expected, f"Expected {expected!r}; got {output!r}")
    elif language == "ts":
        tsc = versioned_tool("tsc")
        path = directory / "example.ts"
        path.write_text(code, encoding="utf-8")
        options = [tsc, "--strict", "--target", "ES2020", "--module", "commonjs"]
        expected = TS_CASES[key]
        if expected is None:
            run(*options, "--noEmit", str(path))
        else:
            node = versioned_tool("node")
            run(*options, "--outDir", str(directory), str(path))
            output = run(node, str(directory / "example.js"), clean_stderr=True)
            require(output == expected, f"Expected {expected!r}; got {output!r}")
    elif language == "javascript":
        path = directory / "example.mjs"
        path.write_text(code, encoding="utf-8")
        run(versioned_tool("node"), str(path), clean_stderr=True)
    elif language == "kotlin":
        compiler, java = versioned_tool("kotlinc"), executable("java")
        path, jar = directory / "Example.kt", directory / "example.jar"
        path.write_text(code, encoding="utf-8")
        run(compiler, str(path), "-include-runtime", "-d", str(jar), timeout=180)
        run(java, "-jar", str(jar), clean_stderr=True)
    else:
        raise ValueError(f"Unknown language: {language}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--allow-missing", action="store_true",
                        help="Report absent tools/versions as skips; not a complete run")
    args = parser.parse_args()
    examples = load_examples()
    require({key: language for key, (language, _) in examples.items()} == EXPECTED,
            "Example coverage mismatch: update runtime cases with Markdown changes")
    passed, skipped, failed = 0, 0, 0
    for key, (language, code) in examples.items():
        try:
            with tempfile.TemporaryDirectory(prefix="skill-example-") as tmp:
                verify(key, language, code, Path(tmp))
            passed += 1
            print(f"PASS {key}", flush=True)
        except MissingTool as error:
            if args.allow_missing:
                skipped += 1
                print(f"SKIP {key}: {error}", flush=True)
            else:
                failed += 1
                print(f"FAIL {key}: {error}", flush=True)
        except (ValueError, RuntimeError, OSError, subprocess.TimeoutExpired) as error:
            failed += 1
            print(f"FAIL {key}: {error}", flush=True)
    print(f"Examples: {passed} passed, {skipped} skipped, {failed} failed")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
