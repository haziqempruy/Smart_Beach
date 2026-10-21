import heapq, math, random, sys, time
from mcrcon import MCRcon

# ==========================================
# BAGIAN 1: FUZZY LOGIC
# ==========================================
def trapmf(x, a, b, c, d):
    if x < a or x > d: return 0.0
    if b <= x <= c: return 1.0
    if x < b: return (x - a) / (b - a)
    return (d - x) / (d - c)

VARIABEL = {
    "gel": {"rendah": (0.0, 0.0, 0.5, 1.2), "sedang": (0.8, 1.6, 1.6, 2.4), "tinggi": (2.0, 2.8, 4.0, 4.0)},
    "arus": {"lemah": (0.0, 0.0, 0.2, 0.6), "sedang": (0.4, 0.8, 0.8, 1.2), "kuat": (1.0, 1.4, 2.0, 2.0)},
    "pad": {"sepi": (0, 0, 20, 50), "padat": (30, 60, 100, 100)}
}

ATURAN = [
    ([("gel", "rendah"), ("arus", "lemah")],  10),
    ([("gel", "rendah"), ("arus", "sedang")], 30),
    ([("gel", "sedang"), ("arus", "lemah")],  35),
    ([("gel", "sedang"), ("arus", "sedang")], 55),
    ([("gel", "tinggi")],                      85),
    ([("arus", "kuat")],                       90),
    ([("gel", "sedang"), ("pad", "padat")],   70),
    ([("arus", "sedang"), ("pad", "padat")],  70),
]

def skor_bahaya(gel, arus, pad):
    gel = min(max(gel, 0.0), 4.0)
    arus = min(max(arus, 0.0), 2.0)
    pad = min(max(pad, 0), 100)
    
    mu = {(v, s): trapmf(val, *p) for v, val in zip(["gel","arus","pad"], [gel,arus,pad]) for s, p in VARIABEL[v].items()}
    kekuatan = [min(mu[c] for c in kondisi) for kondisi, _ in ATURAN]
    pembagi = sum(kekuatan)
    return sum(k * out for k, (_, out) in zip(kekuatan, ATURAN)) / pembagi if pembagi else 0.0

def level_bendera(skor):
    if skor < 35: return "Hijau"
    if skor < 65: return "Kuning"
    return "Merah"

def zona_ditutup(level, zona_anak):
    return level == "Merah" or (level == "Kuning" and zona_anak)


# ==========================================
# BAGIAN 2: PETA ABSOLUT & A* SEARCH
# ==========================================
def biaya_node(node, hasil_zona):
    x, z = node
    jarak_terdekat = float("inf")
    skor_zona_aktif = 50.0 
    
    for h in hasil_zona:
        jarak = math.hypot(x - h["x"], z - h["z"])
        if jarak < jarak_terdekat:
            jarak_terdekat = jarak
            skor_zona_aktif = h["skor"]
                
    return 3.0 * (1 + skor_zona_aktif / 50)

def tetangga(node):
    x, z = node
    for dx, dz in [(0, 1), (1, 0), (-1, 0), (0, -1)]:
        if 150 <= x + dx <= 450 and -350 <= z + dz <= -50: 
            yield (x + dx, z + dz)  

def heuristik(node, tujuan):
    return math.hypot(node[0] - tujuan[0], node[1] - tujuan[1])

def a_star(mulai, tujuan, hasil_zona):
    pq, urut = [(heuristik(mulai, tujuan), 0, 0.0, mulai)], 1
    asal, g_terbaik = {mulai: None}, {mulai: 0.0}
    
    while pq:
        f, _, g, n = heapq.heappop(pq)
        if g > g_terbaik.get(n, float("inf")): continue
        if n == tujuan:
            jalur, curr = [], n
            while curr is not None:
                jalur.append(curr); curr = asal[curr]
            return jalur[::-1], g
            
        for t in tetangga(n):
            g_baru = g + biaya_node(t, hasil_zona)
            if g_baru < g_terbaik.get(t, float("inf")):
                g_terbaik[t] = g_baru
                asal[t] = n
                heapq.heappush(pq, (g_baru + heuristik(t, tujuan), urut, g_baru, t))
                urut += 1
    return None, float("inf")


# ==========================================
# BAGIAN 3: EKSEKUSI DATA SPASIAL & 4 SKENARIO
# ==========================================
MODE = sys.argv[1].lower() if len(sys.argv) > 1 else "random"

ZONA_TEMPLATE = [
    {"nama": "Zona 1", "zona_anak": False, "x": 311, "y": 63, "z": -225},
    {"nama": "Zona 2", "zona_anak": True,  "x": 281, "y": 63, "z": -234},
    {"nama": "Zona 3", "zona_anak": False, "x": 259, "y": 63, "z": -229},
    {"nama": "Zona 4", "zona_anak": False, "x": 228, "y": 63, "z": -215},   
]

KONDISI_ZONA = []

if MODE in ["case1", "aman", "green"]:
    print(">>> MODE CASE 1: SEMUA ZONA AMAN (ALL GREEN) <<<")
    KONDISI_ZONA = [
        {**ZONA_TEMPLATE[0], "gel": 0.3, "arus": 0.1, "pad": 15},
        {**ZONA_TEMPLATE[1], "gel": 0.4, "arus": 0.2, "pad": 25},
        {**ZONA_TEMPLATE[2], "gel": 0.5, "arus": 0.1, "pad": 10},
        {**ZONA_TEMPLATE[3], "gel": 0.2, "arus": 0.1, "pad": 20},
    ]

elif MODE in ["case2", "ripcurrent", "zona3"]:
    print(">>> MODE CASE 2: ARUS PECAH LOKAL (ZONA 3 BAHAYA/MERAH) <<<")
    KONDISI_ZONA = [
        {**ZONA_TEMPLATE[0], "gel": 0.4, "arus": 0.2, "pad": 20},
        {**ZONA_TEMPLATE[1], "gel": 0.5, "arus": 0.3, "pad": 30},
        {**ZONA_TEMPLATE[2], "gel": 3.2, "arus": 1.8, "pad": 10},
        {**ZONA_TEMPLATE[3], "gel": 1.1, "arus": 0.5, "pad": 40},
    ]

elif MODE in ["case3", "anak", "kuning"]:
    print(">>> MODE CASE 3: PROTEKSI ZONA ANAK (ZONA 1 & 2 KUNING) <<<")
    KONDISI_ZONA = [
        {**ZONA_TEMPLATE[0], "gel": 1.2, "arus": 0.5, "pad": 30},
        {**ZONA_TEMPLATE[1], "gel": 1.2, "arus": 0.5, "pad": 40},
        {**ZONA_TEMPLATE[2], "gel": 0.4, "arus": 0.2, "pad": 15},
        {**ZONA_TEMPLATE[3], "gel": 0.3, "arus": 0.1, "pad": 10},
    ]

elif MODE in ["case4", "badai", "red"]:
    print(">>> MODE CASE 4: BADAI EKSTREM (SEMUA ZONA MERAH) <<<")
    KONDISI_ZONA = [
        {**ZONA_TEMPLATE[0], "gel": 3.0, "arus": 1.5, "pad": 80},
        {**ZONA_TEMPLATE[1], "gel": 3.5, "arus": 1.7, "pad": 90},
        {**ZONA_TEMPLATE[2], "gel": 3.2, "arus": 1.6, "pad": 70},
        {**ZONA_TEMPLATE[3], "gel": 4.0, "arus": 2.0, "pad": 85},
    ]

else:
    print(">>> MODE ACAK: GENERASI SKENARIO CUACA AUTOMATIS <<<")
    for z in ZONA_TEMPLATE:
        skenario = random.choice(["aman", "aman", "waspada", "bahaya"])
        if skenario == "aman":
            gel_acak, arus_acak, pad_acak = round(random.uniform(0.0, 0.6), 1), round(random.uniform(0.0, 0.3), 1), random.randint(0, 20)
        elif skenario == "waspada":
            gel_acak, arus_acak, pad_acak = round(random.uniform(0.8, 1.5), 1), round(random.uniform(0.4, 0.8), 1), random.randint(20, 50)
        else:
            gel_acak, arus_acak, pad_acak = round(random.uniform(2.0, 3.5), 1), round(random.uniform(1.0, 1.8), 1), random.randint(60, 100)
        
        KONDISI_ZONA.append({**z, "gel": gel_acak, "arus": arus_acak, "pad": pad_acak})

print("\n--- STATUS PANTAI SAAT INI ---")
hasil_zona = []
for z in KONDISI_ZONA:
    skor = skor_bahaya(z["gel"], z["arus"], z["pad"])
    level = level_bendera(skor)
    hasil_zona.append({**z, "skor": skor, "level": level, "tutup": zona_ditutup(level, z["zona_anak"])})
    print(f"[{z['nama']}] Gel: {z['gel']}m | Arus: {z['arus']}m/s | Padat: {z['pad']} org -> SKOR: {skor:.1f} ({level})")
print("------------------------------\n")

SEMUA_MERAH = all(z["level"] == "Merah" for z in hasil_zona)
zona_kritis = max(hasil_zona, key=lambda item: item["skor"])

if zona_kritis["skor"] < 35:
    ADA_KORBAN = False
    KORBAN = None
    jalur_astar = None
    print("[INFO] Semua zona berstatus AMAN (Hijau). Tidak ada skenario korban terseret arus.")
else:
    ADA_KORBAN = True
    korban_x = zona_kritis["x"] + random.randint(-4, 4)
    korban_z = zona_kritis["z"] + random.randint(20, 30) 
    KORBAN = (korban_x, korban_z)

    print(f"[ALERT] Korban terseret arus di area {zona_kritis['nama']} (Skor Bahaya: {zona_kritis['skor']:.1f})")
    
    pos_penjaga = {"Pos Utama": (341, -271)}
    for h in hasil_zona:
        pos_penjaga[f"Pos {h['nama']}"] = (h["x"], h["z"])

    jarak_terdekat = float("inf")
    pos_terpilih = ""
    koord_awal = None

    for nama_pos, koord in pos_penjaga.items():
        jarak = math.hypot(koord[0] - KORBAN[0], koord[1] - KORBAN[1])
        if jarak < jarak_terdekat:
            jarak_terdekat = jarak
            pos_terpilih = nama_pos
            koord_awal = koord

    print(f"[INFO] Mengevaluasi jarak dari 5 Pos Penjaga Pantai...")
    print(f"[ALERT] -> '{pos_terpilih}' terpilih sebagai pos tercepat untuk merespons!")
    print(f"[ALERT] Menggambar rute evakuasi dari {pos_terpilih} {koord_awal} ke {KORBAN}...")

    jalur_astar, total_biaya = a_star(koord_awal, KORBAN, hasil_zona)


# ==========================================
# BAGIAN 4: MINECRAFT ADAPTER & RCON
# ==========================================
WOOL = {"Hijau": "lime_wool", "Kuning": "yellow_wool", "Merah": "red_wool"}

class AdapterMinecraft:
    def __init__(self, mcr):
        self.mcr = mcr

    def bersihkan_jalur_lama(self):
        print("Menyapu bersih sisa jalur wool sebelumnya (Peta aman)...")
        for x_start in range(150, 450, 100):
            x_end = min(x_start + 99, 450)
            for z_start in range(-350, -50, 100):
                z_end = min(z_start + 99, -50)
                self.mcr.command(f"fill {x_start} 63 {z_start} {x_end} 63 {z_end} air replace light_blue_wool")
                self.mcr.command(f"fill {x_start} 63 {z_start} {x_end} 63 {z_end} air replace black_wool")

    def atur_cuaca(self, badai_ekstrem):
        if badai_ekstrem:
            print(">>> [PERINGATAN] Seluruh zona MERAH! Memicu badai petir (Thunderstorm) di Minecraft! <<<")
            self.mcr.command("weather thunder")
        else:
            print(">>> [INFO] Setidaknya ada 1 zona aman/waspada. Mengubah cuaca menjadi cerah. <<<")
            self.mcr.command("weather clear")

    def pasang_bendera(self, hasil):
        print("Memasang tiang lurus tinggi dan bendera Fuzzy...")
        zona_tertutup = [] # Menyimpan daftar zona yang ditutup
        
        for h in hasil:
            x, y, z = h["x"], h["y"], h["z"]
            self.mcr.command(f"setblock {x+1} {y+1} {z} air")
            self.mcr.command(f"setblock {x+1} {y+2} {z} air")
            for ketinggian in range(5):
                self.mcr.command(f"setblock {x} {y + ketinggian} {z} oak_fence")
            self.mcr.command(f"setblock {x} {y + 5} {z} {WOOL[h['level']]}")
            
            if h["tutup"]:
                # Catat nama zona yang ditutup
                zona_tertutup.append(h["nama"])
                # Tetap kirim riwayat log ke pojok kiri bawah (chat)
                self.mcr.command(f'tellraw @a {{"text":"[Smart Beach AI] {h["nama"]} DITUTUP (Skor: {h["skor"]:.1f})", "color":"red"}}')

        # --- MUNCULKAN TITLE RANGKUMAN DI TENGAH LAYAR ---
        if len(zona_tertutup) > 0:
            self.mcr.command("title @a times 10 100 20") # Muncul selama 5 detik
            
            if len(zona_tertutup) == 4:
                # Jika 4 zona tutup semua (Case 4)
                sub_judul = '{"text":"Kenaikan volume & kecepatan air terdeteksi!", "color":"yellow"}'
                judul = '{"text":"GELOMBANG EKSTREM!", "color":"dark_red", "bold":true}'
            else:
                # Jika 1, 2, atau 3 zona yang tutup (Case 2 / Case 3)
                nama_gabungan = " & ".join(zona_tertutup)
                sub_judul = '{"text":"Harap hindari area tersebut!", "color":"yellow"}'
                judul = f'{{"text":"{nama_gabungan} DITUTUP!", "color":"red", "bold":true}}'

            self.mcr.command(f"title @a subtitle {sub_judul}")
            self.mcr.command(f"title @a title {judul}")

    def spawn_pengunjung(self, hasil, ada_korban):
        print("Mendatangkan pengunjung...")
        self.mcr.command("execute positioned 270 63 -220 run kill @e[type=villager,distance=..150]")
        
        if ada_korban and KORBAN:
            self.mcr.command(f"summon villager {KORBAN[0]} 64 {KORBAN[1]} {{CustomName:'\"Korban\"', CustomNameVisible:1b}}")
        
        for h in hasil:
            jumlah_npc = h["pad"] // 5
            for _ in range(jumlah_npc):
                acak_x = h["x"] + random.randint(-6, 6)
                acak_z = h["z"] + random.randint(5, 12)
                self.mcr.command(f"summon villager {acak_x} {h['y'] + 1} {acak_z}") 

    def gambar_jalur(self, jalur):
        print(f"Menggambar rute A* Search ({len(jalur)} blok)...")
        self.mcr.command(f"setblock {KORBAN[0]} 63 {KORBAN[1]} black_wool") 
        for x, z in jalur[:-1]:
            self.mcr.command(f"setblock {x} 63 {z} light_blue_wool")

# ==========================================
# EKSEKUSI MAIN SCRIPT
# ==========================================
if __name__ == "__main__":
    print("Memulai Skrip Smart Beach AI...")
    try:
        with MCRcon("127.0.0.1", "rahasia123", 25575, timeout=5) as mcr:
            mc = AdapterMinecraft(mcr)
            
            mc.bersihkan_jalur_lama() 
            mc.atur_cuaca(SEMUA_MERAH) 
            mc.spawn_pengunjung(hasil_zona, ADA_KORBAN) 
            mc.pasang_bendera(hasil_zona)
            
            if jalur_astar:
                mc.gambar_jalur(jalur_astar)
            elif ADA_KORBAN and not jalur_astar:
                print("Gagal menemukan jalur! Area korban di luar jangkauan scan peta.")
                
            print("\n>>> DEMO SELESAI DIEKSEKUSI! Silakan cek di dalam game. <<<")
    except Exception as e:
        print(f"\n[ERROR] Gagal terhubung atau terjadi kesalahan! Error: {e}")