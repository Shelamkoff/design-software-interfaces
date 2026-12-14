"""Check the expected observable behavior of the paired eval fixtures."""
from __future__ import annotations

import argparse
import secrets
import subprocess
import tempfile
from pathlib import Path

from check_examples import (executable, require_completion, run, typescript_options, versioned_tool)
from validate import ROOT, read_json, require, resolve_fixture

CATALOG = r"""
$c = new Catalog();
$c->add('A');
$result = $c->items();
$c->add('B');
echo json_encode(iterator_to_array($result)), PHP_EOL;
"""
EXCEPTIONS = r"""
$adapter = new Adapter();
foreach ([fn() => throw new ProviderUnavailable('down'), fn() => throw new TypeError('bug'), fn() => []] as $provider) {
    try { $adapter->read($provider); echo 'OK '; }
    catch (Throwable $e) { echo get_class($e), ':', $e->getPrevious() ? get_class($e->getPrevious()) : '-', ' '; }
}
echo PHP_EOL;
"""
CONVERTER = r"""
$codec = new class implements Codec {
    public function supports(string $source, string $target): bool { return true; }
    public function convert(string $bytes, string $target): string { return 'ok'; }
};
foreach ([[], [$codec], [$codec, $codec]] as $list) {
    $converter = new Converter($list);
    try { echo $converter->canConvertFormat('a', 'b') ? 'true' : 'false'; }
    catch (Throwable $e) { echo get_class($e); }
    echo '/';
    try { echo $converter->convert('x', 'a', 'b'); }
    catch (Throwable $e) { echo get_class($e); }
    echo ' ';
}
echo PHP_EOL;
"""
PHP_PROBES = {
    "F01": (CATALOG, '["A","B"]\n'),
    "F02": (CATALOG, '["A","B"]\n'),
    "F05": (None, "TypeError\n"),
    "F06": ("", ""),
    "F07": (EXCEPTIONS, "AdapterReadFailure:ProviderUnavailable AdapterReadFailure:TypeError AdapterReadFailure:TypeError \n"),
    "F08": (EXCEPTIONS, "AdapterReadFailure:ProviderUnavailable TypeError:- TypeError:- \n"),
    "F11": (CONVERTER, "false/NoCodec true/ok true/AmbiguousCodec \n"),
    "F12": (CONVERTER, "false/NoCodec true/ok AmbiguousCodec/AmbiguousCodec \n"),
}
TS_PROBE = """
const owner = new Settings();
const view = owner.get();
const writable: {limit: number} = view;
writable.limit = 99;
console.log(owner.get().limit);
"""
KOTLIN_PROBE = """
fun main() {
    try { println(Positive.of(1).copy(value = -1)) }
    catch (e: IllegalArgumentException) { println("IllegalArgumentException") }
}
"""
EXPECTED = {**{key: "php" for key in PHP_PROBES},
            "F03": "ts", "F04": "ts", "F09": "kt", "F10": "kt"}


def verify_fixture(key: str, source: str, directory: Path) -> None:
    marker = "FIXTURE_COMPLETE_" + secrets.token_hex(16)
    lang = EXPECTED[key]
    if lang == "php":
        php = executable("php")
        probe, expected = PHP_PROBES[key]
        if probe is None:
            # F05 must fail at the nominal call with the original parent roles.
            fixture = directory / "fixture.php"
            fixture.write_text(source, encoding="utf-8")
            source = """<?php
try {
    require __DIR__ . '/fixture.php';
} catch (TypeError $e) {
    if (($e->getTrace()[0]['function'] ?? null) !== 'accept'
        || !is_a(Source::class, Reader::class, true)
        || !is_a(Source::class, Seekable::class, true)
        || is_a(Source::class, SeekableReader::class, true)
        || (string)(new ReflectionFunction('accept'))->getParameters()[0]->getType() !== SeekableReader::class) {
        throw $e;
    }
    echo get_class($e), PHP_EOL;
}
"""
            probe = ""
        path = directory / "probe.php"
        path.write_text(source + "\n" + probe + f"\necho '{marker}', PHP_EOL;\n", encoding="utf-8")
        run(php, "-l", str(path), clean_stderr=True)
        output = run(php, "-d", "display_errors=stderr", "-d", "error_reporting=-1",
                     str(path), clean_stderr=True)
    elif lang == "ts":
        path = directory / "probe.ts"
        path.write_text(source + TS_PROBE + f"\nconsole.log('{marker}');\n", encoding="utf-8")
        run(*typescript_options(directory), "--outDir", str(directory), str(path))
        output = run(versioned_tool("node"), str(path.with_suffix(".js")), clean_stderr=True)
        expected = "99\n"
    else:
        compiler = versioned_tool("kotlinc")
        # F09/F10 specifically demonstrate Kotlin 1.9 generated copy visibility.
        proc = subprocess.run([compiler, "-version"], text=True, capture_output=True, check=True)
        require("kotlinc-jvm 1.9." in proc.stdout + proc.stderr,
                "Kotlin fixture probes require Kotlin 1.9.x")
        path, jar = directory / "Probe.kt", directory / "probe.jar"
        path.write_text(source + KOTLIN_PROBE.replace("\n}", f'\n    println("{marker}")\n}}'),
                        encoding="utf-8")
        run(compiler, str(path), "-include-runtime", "-d", str(jar), timeout=180)
        output = run(executable("java"), "-jar", str(jar), clean_stderr=True)
        expected = "Positive(value=-1)\n" if key == "F09" else "IllegalArgumentException\n"
    require_completion(output, expected, marker)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--language", choices=("php", "ts", "kt"), action="append")
    args = parser.parse_args()
    cases = read_json(ROOT / "evals" / "cases.json")
    fixtures = {Path(case["fixture"]).stem: resolve_fixture(case["fixture"])
                for case in cases if "fixture" in case}
    require(set(fixtures) == set(EXPECTED), "Fixture probe coverage mismatch")
    require(all(path.suffix == "." + EXPECTED[key] for key, path in fixtures.items()),
            "Unexpected fixture language")
    selected = {key: path for key, path in fixtures.items()
                if not args.language or EXPECTED[key] in args.language}
    require(bool(selected), "No selected fixtures")
    for key, path in sorted(selected.items()):
        with tempfile.TemporaryDirectory(prefix="fixture-check-") as tmp:
            verify_fixture(key, path.read_text(encoding="utf-8"), Path(tmp))
        print(f"PASS {key}", flush=True)
    print(f"Fixtures: {len(selected)} passed")


if __name__ == "__main__":
    main()
