<?php
declare(strict_types=1);

interface ReadFailure extends Throwable {}
final class AdapterReadFailure extends RuntimeException implements ReadFailure {}
final class ProviderUnavailable extends RuntimeException {}

final class Adapter
{
    /** @throws ReadFailure on expected provider unavailability. */
    public function read(callable $provider): string
    {
        try {
            return $provider();
        } catch (ProviderUnavailable $error) {
            throw new AdapterReadFailure('Read failed', 0, $error);
        }
    }
}
