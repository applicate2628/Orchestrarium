use orche_publication_match as publication_engine;
mod protocol;

fn main() -> Result<(), publication_engine::Failure> {
    protocol::run(std::env::args().any(|arg| arg == "--serial"))
}
