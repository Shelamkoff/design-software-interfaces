<?php
declare(strict_types=1);

interface Codec
{
    public function supports(string $source, string $target): bool;
    public function convert(string $bytes, string $target): string;
}

final class Converter
{
    /** @param list<Codec> $codecs */
    public function __construct(private readonly array $codecs) {}

    public function canConvertFormat(string $source, string $target): bool
    {
        try {
            $this->resolve($source, $target);
            return true;
        } catch (NoCodec) {
            return false;
        }
    }

    public function convert(string $bytes, string $source, string $target): string
    {
        return $this->resolve($source, $target)->convert($bytes, $target);
    }

    private function resolve(string $source, string $target): Codec
    {
        $matches = array_values(array_filter($this->codecs,
            fn (Codec $codec) => $codec->supports($source, $target)));
        if (count($matches) === 0) {
            throw new NoCodec();
        }
        if (count($matches) !== 1) {
            throw new AmbiguousCodec();
        }
        return $matches[0];
    }
}

final class NoCodec extends RuntimeException {}
final class AmbiguousCodec extends RuntimeException {}
