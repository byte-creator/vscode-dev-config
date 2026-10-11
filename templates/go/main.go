package main

import "fmt"

func add(left, right int) int {
	return left + right
}

func main() {
	result := add(2, 3)
	fmt.Printf("Go: %d\n", result)
}
