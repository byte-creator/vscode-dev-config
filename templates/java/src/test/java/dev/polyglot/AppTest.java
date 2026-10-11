package dev.polyglot;

import static org.junit.jupiter.api.Assertions.assertEquals;

import org.junit.jupiter.api.Test;

class AppTest {
    @Test
    void addsPositiveNumbers() {
        assertEquals(5, App.add(2, 3));
    }

    @Test
    void addsOppositeNumbers() {
        assertEquals(0, App.add(-2, 2));
    }
}
