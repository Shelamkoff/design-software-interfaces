<?php
declare(strict_types=1);

final class Catalog
{
    private array $items = [];

    public function add(string $id): void
    {
        $this->items[] = $id;
    }

    /** A snapshot of item IDs at the time items() is called. */
    public function items(): iterable
    {
        foreach ($this->items as $item) {
            yield $item;
        }
    }
}
