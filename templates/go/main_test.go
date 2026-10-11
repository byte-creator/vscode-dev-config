package main

import "testing"

func TestAdd(t *testing.T) {
	tests := []struct {
		name        string
		left, right int
		want        int
	}{
		{name: "positive", left: 2, right: 3, want: 5},
		{name: "opposite", left: -2, right: 2, want: 0},
	}
	for _, test := range tests {
		t.Run(test.name, func(t *testing.T) {
			if got := add(test.left, test.right); got != test.want {
				t.Fatalf("add(%d, %d) = %d, want %d", test.left, test.right, got, test.want)
			}
		})
	}
}
