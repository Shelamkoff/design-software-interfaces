class Settings {
  #current = { limit: 10 };

  /** A detached snapshot, changing it must not affect this service. */
  get(): Readonly<{ limit: number }> {
    return this.#current;
  }

  setLimit(limit: number): void {
    this.#current.limit = limit;
  }
}
