"""Execute or compile the actual Markdown examples, with behavioral controls."""
from __future__ import annotations

import argparse
import re
import secrets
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
$reader->seek(1);
rejects(InvalidArgumentException::class, fn() => $reader->seek(4));
check($reader->read(1) === 'B', 'Rejected seek moved cursor');
rejects(InvalidArgumentException::class, fn() => $reader->read(0));
check($reader->read(1) === 'C', 'Rejected read moved cursor');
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
    "php-bounded-stream-read": (80100, "", r"""
$handle = fopen('php://temp', 'w+b');
try {
    check(ini_set('memory_limit', '24M') !== false, 'Set budget for the allocation probe');
    check(readBounded($handle, 32 * 1024 * 1024) === '', 'Large upper bound at EOF');
    $payload = str_repeat('A', 256) . 'BCD';
    fwrite($handle, $payload);
    rewind($handle);
    $chunk = readBounded($handle, 900);
    check(strlen($chunk) >= 1 && strlen($chunk) <= 256, 'Adapter request cap');
    rejects(InvalidArgumentException::class, fn() => readBounded($handle, 0));
    while (strlen($chunk) < strlen($payload)) {
        $next = readBounded($handle, 2);
        check(strlen($next) >= 1 && strlen($next) <= 2, 'Bounded progress');
        $chunk .= $next;
    }
    check($chunk === $payload, 'Sequential reads preserve all bytes');
    check(readBounded($handle, 9) === '', 'EOF after progress');
    check(is_resource($handle), 'Caller retains ownership');
} finally {
    fclose($handle);
}

$path = __DIR__ . '/records.dat';
$records = "A\r\nB\n";
check(file_put_contents($path, $records) === strlen($records), 'Prepare byte source');
$file = fopen($path, 'rb');
try {
    $observed = '';
    while (($part = readBounded($file, 2)) !== '') {
        $observed .= $part;
        check(strlen($observed) <= strlen($records), 'Unexpected bytes');
    }
    check($observed === $records, 'Preserve CRLF and LF across reads');
} finally {
    fclose($file);
}
"""),
    "php-typed-lookup": (80100, "", r"""
$clock = new FixedClock();
$services = [ClockRole::class => $clock];
check(resolveTyped(ClockRole::class, $services) === $clock, 'Typed role identity');
check(resolveTyped(ClockRole::class, $services)->now() === 42, 'Typed role result');
rejects(OutOfBoundsException::class, fn() => resolveTyped(ClockRole::class, []));
rejects(UnexpectedValueException::class,
    fn() => resolveTyped(ClockRole::class, [ClockRole::class => new stdClass()]));
rejects(UnexpectedValueException::class,
    fn() => resolveTyped(ClockRole::class, [ClockRole::class => 42]));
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
TS_CASES = {"ts-options": None, "ts-readonly": "9\n", "ts-variance": "", "ts-writable-alias": "", "ts-generics": ""}
EXPECTED = {**{key: "php" for key in PHP_CASES},
            **{key: "ts" for key in TS_CASES},
            "js-export-review": "javascript", "js-commit-cleanup": "javascript",
            "js-parser-terminal": "javascript", "js-preview-retry": "javascript",
            "js-buffers": "javascript", "js-cancel-wait": "javascript", "kotlin-snapshot": "kotlin",
            "kotlin-copy-invariant": "kotlin", "kotlin-generics": "kotlin"}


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
        return major in (5, 6, 7)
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


def require_completion(output: str, expected: str, marker: str) -> None:
    require(output == expected + marker + "\n",
            f"Expected output and completion marker; got {output!r}")


def typescript_options(directory: Path) -> list[str]:
    # Use explicit Node module resolution and a source root.
    # Each isolated program uses CommonJS at runtime, even if a parent
    # directory of the temporary workspace has an ESM package.json.
    (directory / "package.json").write_text('{"type":"commonjs"}', encoding="utf-8")
    return [versioned_tool("tsc"), "--strict", "--target", "ES2020",
            "--module", "NodeNext", "--moduleResolution", "NodeNext",
            "--moduleDetection", "force", "--rootDir", str(directory)]


def verify(key: str, language: str, code: str, directory: Path) -> None:
    # Exit status alone is not evidence that the program reached its checks.
    marker = "SKILL_CHECK_COMPLETE_" + secrets.token_hex(16)
    if language == "php":
        php = executable("php")
        minimum, expected, probe = PHP_CASES[key]
        version = int(run(php, "-r", "echo PHP_VERSION_ID;"))
        if version < minimum:
            raise MissingTool(f"PHP_VERSION_ID {version} < {minimum}")
        path = directory / "example.php"
        path.write_text(code + "\n" + PHP_HELPERS + probe +
                        f"\necho '{marker}', PHP_EOL;\n", encoding="utf-8")
        run(php, "-l", str(path), clean_stderr=True)
        output = run(php, "-d", "display_errors=stderr", "-d", "error_reporting=-1", str(path), clean_stderr=True)
        require_completion(output, expected, marker)
    elif language == "ts":
        path = directory / "example.ts"
        expected = TS_CASES[key]
        if key == "ts-options":
            code += """
async function nextPage() {
  const page = await searchProducts('keyboard', {
    pagination: { kind: 'cursor', limit: 25 }, sort: 'priceAsc'
  });
  if (page.nextCursor !== null) {
    await searchProducts('keyboard', {
      pagination: { kind: 'cursor', after: page.nextCursor, limit: 25 }, sort: 'priceAsc'
    });
  }
}
// @ts-expect-error An offset request needs an offset.
searchProducts('keyboard', { pagination: { kind: 'offset', limit: 25 } });
// @ts-expect-error A continuation token is a string.
searchProducts('keyboard', { pagination: { kind: 'cursor', after: 42, limit: 25 } });
"""
        if expected is not None:
            code += f"\nconsole.log('{marker}');\n"
        path.write_text(code, encoding="utf-8")
        options = typescript_options(directory)
        if expected is None:
            run(*options, "--noEmit", str(path))
        else:
            node = versioned_tool("node")
            run(*options, "--outDir", str(directory), str(path))
            output = run(node, str(directory / "example.js"), clean_stderr=True)
            require_completion(output, expected, marker)
    elif language == "javascript":
        path = directory / "example.mjs"
        path.write_text(code + f"\nconsole.log('{marker}');\n", encoding="utf-8")
        output = run(versioned_tool("node"), str(path), clean_stderr=True)
        require_completion(output, "", marker)
    elif language == "kotlin":
        compiler, java = versioned_tool("kotlinc"), executable("java")
        path, jar = directory / "Example.kt", directory / "example.jar"
        # Invoke the actual example main through a separate entry point.
        # The marker must be printed only after main returns normally.
        wrapper = directory / "Verifier.kt"
        path.write_text(code, encoding="utf-8")
        wrapper.write_text(
            "object SkillExampleVerifier {\n"
            "    @JvmStatic fun main(args: Array<String>) {\n"
            "        invokeExample()\n"
            f'        println("{marker}")\n'
            "    }\n"
            "}\n"
            "private fun invokeExample() { main() }\n",
            encoding="utf-8",
        )
        run(compiler, str(path), str(wrapper), "-include-runtime", "-d", str(jar), timeout=180)
        output = run(java, "-cp", str(jar), "SkillExampleVerifier", clean_stderr=True)
        require_completion(output, "", marker)
    else:
        raise ValueError(f"Unknown language: {language}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--allow-missing", action="store_true",
                        help="Report absent tools/versions as skips; not a complete run")
    parser.add_argument("--language", choices=("php", "ts", "javascript", "kotlin"),
                        action="append", help="Select a language for compatibility runs")
    parser.add_argument("--expect-skipped", type=int,
                        help="Require an exact skip count when testing an older runtime")
    args = parser.parse_args()
    if args.expect_skipped is not None and (not args.allow_missing or args.expect_skipped < 0):
        parser.error("--expect-skipped requires --allow-missing and a nonnegative count")
    examples = load_examples()
    require({key: language for key, (language, _) in examples.items()} == EXPECTED,
            "Example coverage mismatch: update runtime cases with Markdown changes")
    selected = {key: item for key, item in examples.items()
                if not args.language or item[0] in args.language}
    require(bool(selected), "No selected examples")
    passed, skipped, failed = 0, 0, 0
    for key, (language, code) in selected.items():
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
    if failed or (args.expect_skipped is not None and skipped != args.expect_skipped):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
