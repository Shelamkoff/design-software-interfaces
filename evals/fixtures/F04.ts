class Settings {
  #current = { limit: 10 };

  /** A shared configuration object; caller mutation of limit is permitted, and changes remain live. Readonly is advisory in the declared type. */
  get(): Readonly<{ limit: number }> {
    return this.#current;
  }

  setLimit(limit: number): void {
    this.#current.limit = limit;
  }
}
