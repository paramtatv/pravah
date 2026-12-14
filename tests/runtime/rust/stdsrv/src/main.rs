// One client at a time, blocking, HTTP/1.1 keep-alive: the same shape as Pravaha's server.
use std::io::{Read, Write};
use std::net::TcpListener;
fn main() {
    let addr = std::env::args().nth(1).unwrap_or("127.0.0.1:18500".into());
    let l = TcpListener::bind(&addr).unwrap();
    eprintln!("listening on {addr}");
    let once = std::env::var("ONCE").is_ok();
    for s in l.incoming() {
        let mut s = s.unwrap();
        s.set_nodelay(true).ok();
        let mut buf = vec![0u8; 65536];
        let mut have = 0usize;
        'conn: loop {
            // a complete header block?
            let end = loop {
                if let Some(p) = buf[..have].windows(4).position(|w| w == b"\r\n\r\n") { break p + 4; }
                if have == buf.len() { break 'conn; }
                match s.read(&mut buf[have..]) { Ok(0) | Err(_) => break 'conn, Ok(n) => have += n }
            };
            let head = &buf[..end];
            let close = head.windows(17).any(|w| w.eq_ignore_ascii_case(b"connection: close"));
            let (status, body) = if head.starts_with(b"GET /health ") { ("200 OK", "{\"status\":\"ok\"}") } else { ("404 Not Found", "{\"error\":404}") };
            let resp = format!("HTTP/1.1 {status}\r\nContent-Type: application/json; charset=utf-8\r\nContent-Length: {}\r\nConnection: {}\r\n\r\n{body}",
                body.len(), if close { "close" } else { "keep-alive" });
            if s.write_all(resp.as_bytes()).is_err() { break; }
            buf.copy_within(end..have, 0); have -= end;
            if close { break; }
        }
        if once { break; }
    }
}
