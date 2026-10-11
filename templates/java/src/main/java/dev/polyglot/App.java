package dev.polyglot;

public final class App {
    private App() {
    }

    public static int add(int left, int right) {
        return left + right;
    }

    public static void main(String[] args) {
        int result = add(2, 3);
        System.out.println("Java: " + result);
    }
}
