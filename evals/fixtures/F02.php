<?php
declare(strict_types=1);

final class Catalog
{
    private array $items = [];

    public function add(string $id): void
    {
        $this->items[] = $id;
    }

    /** Item IDs as of the start of iteration; later additions before iteration are visible. */
    public function items(): iterable
    {
        foreach ($this->items as $item) {
            yield $item;
        }
    }
}
