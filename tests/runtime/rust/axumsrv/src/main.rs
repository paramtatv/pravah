use axum::{routing::get, Router, Json};
#[tokio::main]
async fn main() {
    let addr = std::env::args().nth(1).unwrap_or("127.0.0.1:18600".into());
    let app = Router::new().route("/health", get(|| async { Json(serde_json::json!({"status":"ok"})) }));
    let l = tokio::net::TcpListener::bind(&addr).await.unwrap();
    eprintln!("listening on {addr}");
    axum::serve(l, app).await.unwrap();
}
