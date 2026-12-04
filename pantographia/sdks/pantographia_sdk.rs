//! ZKAEDI PANTOGRAPHIA v4.6 Hardened Rust SDK & 1,024-Vector Differential Kernel
use std::env;
use std::fs;
use std::io::{Read, Write};
use std::net::TcpStream;

fn clamp_range(v: i32, lo: i32, hi: i32) -> i32 {
    if v < lo { lo } else if v > hi { hi } else { v }
}

fn wormhole_w_q10(s_q10: i32, d_q10: i32, e_q10: i32, mut_a: i32, mut_b: i32) -> i32 {
    if mut_a != mut_b || s_q10 < 0 || d_q10 < 0 || e_q10 < 0 {
        return 0;
    }
    let sc = clamp_range(s_q10, 0, 1024);
    let dc = clamp_range(d_q10, 0, 1024);
    let ec = clamp_range(e_q10, 0, 1024);
    let sd = (sc * dc) >> 10;
    let w = (sd * ec) >> 10;
    if w > 1024 { 1024 } else { w }
}

fn budget_reserve_ok(spent: i32, reserved: i32, est: i32, limit: i32) -> i32 {
    if spent < 0 || reserved < 0 || est < 0 || limit < 0 { return 0; }
    if spent > limit - reserved { return 0; }
    if est > (limit - spent - reserved) { return 0; }
    1
}

fn eig_score_q10(info_q10: i32, val_q10: i32, conf_q10: i32, cost_q10: i32) -> i32 {
    if info_q10 < 0 || val_q10 < 0 || conf_q10 < 0 || cost_q10 < 0 { return 0; }
    let ic = clamp_range(info_q10, 0, 16384);
    let vc = clamp_range(val_q10, 0, 1024);
    let cc = clamp_range(conf_q10, 0, 1024);
    let mc = clamp_range(cost_q10, 0, 16384);
    let mut num = (ic * vc) >> 10;
    num = (num * cc) >> 10;
    let denom = 10 + (mc * 10);
    if denom <= 0 { return 0; }
    (num << 10) / denom
}

fn http_get_json(hostport: &str, path: &str) -> String {
    let mut stream = TcpStream::connect(hostport).expect("connect failed");
    let req = format!(
        "GET {} HTTP/1.1\r\nHost: {}\r\nAccept: application/json\r\nConnection: close\r\n\r\n",
        path, hostport
    );
    stream.write_all(req.as_bytes()).expect("write failed");
    let mut buf = Vec::new();
    stream.take(1_048_577).read_to_end(&mut buf).expect("read failed");
    if buf.len() > 1_048_576 { panic!("Response exceeds 1 MiB SDK cap"); }
    let txt = String::from_utf8_lossy(&buf);
    let parts: Vec<&str> = txt.splitn(2, "\r\n\r\n").collect();
    if parts.len() < 2 { panic!("Malformed HTTP response"); }
    let status_line = parts[0].lines().next().unwrap_or("");
    let code: u16 = status_line.split_whitespace().nth(1).and_then(|s| s.parse().ok()).unwrap_or(0);
    if (300..400).contains(&code) { panic!("Redirect HTTP {} blocked by SDK policy", code); }
    if code != 200 { panic!("HTTP error {}", code); }
    parts[1].trim().to_string()
}

fn extract_count(json_txt: &str) -> i32 {
    if let Some(pos) = json_txt.find("\"count\"") {
        let rest = &json_txt[pos + 7..];
        let digits: String = rest.chars().skip_while(|c| !c.is_ascii_digit()).take_while(|c| c.is_ascii_digit()).collect();
        return digits.parse::<i32>().unwrap_or(0);
    }
    0
}

fn main() {
    let args: Vec<String> = env::args().collect();
    if args.len() >= 3 && args[1] == "--diff" {
        let raw = fs::read_to_string(&args[2]).expect("read vecs failed");
        let nums: Vec<i32> = raw
            .split(|c: char| !c.is_ascii_digit() && c != '-')
            .filter(|s| !s.is_empty() && *s != "-")
            .map(|s| s.parse::<i32>().expect("int parse"))
            .collect();
        let mut out = Vec::with_capacity(nums.len() / 6);
        for chunk in nums.chunks_exact(6) {
            let v = match chunk[0] {
                0 => wormhole_w_q10(chunk[1], chunk[2], chunk[3], chunk[4], chunk[5]),
                1 => budget_reserve_ok(chunk[1], chunk[2], chunk[3], chunk[4]),
                _ => eig_score_q10(chunk[1], chunk[2], chunk[3], chunk[4]),
            };
            out.push(v.to_string());
        }
        println!("[{}]", out.join(","));
        return;
    }
    if args.len() < 2 {
        eprintln!("Usage: pantographia_sdk_rs <http://host:port> | --diff <vectors.json>");
        std::process::exit(2);
    }
    let base = args[1].trim_end_matches('/');
    if !base.starts_with("http://") || base.contains('@') {
        panic!("Unsafe or non-loopback HTTP baseUrl for std-only client: {}", base);
    }
    let hostport = &base["http://".len()..];
    let health = http_get_json(hostport, "/health");
    let items = http_get_json(hostport, "/v1/items?limit=1");
    let usd = http_get_json(hostport, "/v1/units/usd");
    println!("{{\"health\":{},\"items_count\":{},\"usd\":{}}}", health, extract_count(&items), usd);
}
