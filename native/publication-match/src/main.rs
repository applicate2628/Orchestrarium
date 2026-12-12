use orche_publication_match::{Failure, protocol};

fn main() -> Result<(), Failure> {
    protocol::run(|| std::env::args().any(|arg| arg == "--serial"))
}
