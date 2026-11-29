<?php
declare(strict_types=1);

interface Reader { public function read(int $size): string; }
interface Seekable { public function seek(int $offset): void; }
interface SeekableReader extends Reader, Seekable {}

final class Source implements Reader, Seekable
{
    public function read(int $size): string { return ''; }
    public function seek(int $offset): void {}
}

function accept(SeekableReader $source): void {}
accept(new Source());
