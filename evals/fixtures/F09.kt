data class Positive private constructor(val value: Int) {
    companion object {
        fun of(value: Int): Positive {
            require(value > 0)
            return Positive(value)
        }
    }
}
