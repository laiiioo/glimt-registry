//! Hello World: the smallest Glimt editor plugin. Its commands greet you in the Console and in
//! Problems, and show how a plugin talks to the editor through the sandboxed host functions.

#[link(wasm_import_module = "glimt")]
unsafe extern "C" {
    fn log(ptr: *const u8, len: i32);
    fn report(ptr: *const u8, len: i32, severity: i32);
    fn now_ms() -> i64;
}

/// Lines in the spirit of the classic first plugin, one picked per run.
const GREETINGS: [&str; 6] = [
    "Hello from your first Glimt plugin.",
    "Every great game started as an empty scene.",
    "Small steps, hot reloads.",
    "The best level is the one you play-test today.",
    "Make it work, then make it pretty.",
    "Ship it, then polish it.",
];

fn say(text: &str) {
    // SAFETY: the host reads `len` bytes from linear memory at `ptr`, both from a live &str.
    unsafe { log(text.as_ptr(), text.len() as i32) }
}

/// The host checks this before a command runs.
#[unsafe(no_mangle)]
pub extern "C" fn glimt_api_version() -> i32 {
    1
}

/// "Say hello": writes a greeting to the Console.
#[unsafe(no_mangle)]
pub extern "C" fn hello() -> i32 {
    // SAFETY: a host call with no arguments.
    let ms = unsafe { now_ms() };
    say(GREETINGS[(ms as u64 % GREETINGS.len() as u64) as usize]);
    0
}

/// "Show a tip in Problems": adds an info row, the way a validator plugin reports.
#[unsafe(no_mangle)]
pub extern "C" fn tip() -> i32 {
    let text = "Hello World plugin: plugins can report into Problems like this.";
    // SAFETY: as in `say`; severity 0 is info.
    unsafe { report(text.as_ptr(), text.len() as i32, 0) };
    0
}
