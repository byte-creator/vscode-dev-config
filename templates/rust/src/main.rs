fn add(left: i32, right: i32) -> i32 {
    left + right
}

fn main() {
    let result = add(2, 3);
    println!("Rust: {result}");
}

#[cfg(test)]
mod tests {
    use super::add;

    #[test]
    fn adds_positive_numbers() {
        assert_eq!(add(2, 3), 5);
    }

    #[test]
    fn adds_opposite_numbers() {
        assert_eq!(add(-2, 2), 0);
    }
}
