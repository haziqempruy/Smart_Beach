import heapq, math, os, random, sys, time
from mcrcon import MCRcon

# Library opsional untuk membuat grafik konvergensi GA (otomatis untuk laporan UAS)
try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    MATPLOTLIB_TERSEDIA = True
except ImportError:
    MATPLOTLIB_TERSEDIA = False


# ==========================================
# BAGIAN 1: FUZZY LOGIC & FIRST-ORDER LOGIC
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
# BAGIAN 2B: GENETIC ALGORITHM MULTI-POS (UAS)
# ==========================================
def optimasi_rute_pos(nama_pos, depot, daftar_korban_pos, hasil_zona, pop_size=6, generasi=40, mutasi_rate=0.25):
    """
    daftar_korban_pos: list tuple (nomor_korban, (x, z)) yang ditugaskan ke pos ini.
    Mengoptimalkan urutan kunjungan terbuka: Depot -> K_a -> K_b -> ...
    """
    waktu_mulai = time.perf_counter()
    jumlah = len(daftar_korban_pos)
    titik_korban = [item[1] for item in daftar_korban_pos]
    nomor_korban = [item[0] for item in daftar_korban_pos]
    semua_titik = [depot] + titik_korban

    cache_jalur = {}
    cache_biaya = {}
    for i in range(len(semua_titik)):
        for j in range(len(semua_titik)):
            if i == j:
                cache_jalur[(i, j)] = [semua_titik[i]]
                cache_biaya[(i, j)] = 0.0
            else:
                jalur_ij, biaya_ij = a_star(semua_titik[i], semua_titik[j], hasil_zona)
                cache_jalur[(i, j)] = jalur_ij if jalur_ij else []
                cache_biaya[(i, j)] = biaya_ij

    def hitung_rute(kromosom):
        urutan = [0] + kromosom
        total_biaya = 0.0
        total_blok = 0
        for idx in range(len(urutan) - 1):
            a, b = urutan[idx], urutan[idx + 1]
            total_biaya += cache_biaya[(a, b)]
            total_blok += max(0, len(cache_jalur[(a, b)]) - 1)
        fitness = 1000.0 / total_biaya if total_biaya > 0 else 0.0
        return fitness, total_biaya, total_blok

    kromosom_awal = list(range(1, jumlah + 1))
    fit_awal, biaya_awal, blok_awal = hitung_rute(kromosom_awal)

    if jumlah == 1:
        jalur_tunggal = cache_jalur[(0, 1)]
        waktu_ms = (time.perf_counter() - waktu_mulai) * 1000.0
        label = f"Korban {nomor_korban[0]}"
        return jalur_tunggal, {
            "nama_pos": nama_pos,
            "jumlah_korban": 1,
            "pakai_ga": False,
            "urutan_korban_terurut": [(1, nomor_korban[0], titik_korban[0])],
            "label_awal": label,
            "label_opt": label,
            "blok_awal": blok_awal,
            "blok_opt": blok_awal,
            "biaya_awal": biaya_awal,
            "biaya_opt": biaya_awal,
            "hemat_blok": 0,
            "persen_hemat": 0.0,
            "best_fitness": fit_awal,
            "riwayat_fitness": [fit_awal] * generasi,
            "log_evolusi": [],
            "waktu_ms": waktu_ms
        }

    # Inisialisasi populasi awal dari rute sekuensial + variasi 1-swap agar evolusi terlihat bertahap
    populasi = [kromosom_awal[:]]
    for _ in range(pop_size - 1):
        individu = kromosom_awal[:]
        i, j = random.sample(range(len(individu)), 2)
        individu[i], individu[j] = individu[j], individu[i]
        populasi.append(individu)

    def order_crossover(p1, p2):
        size = len(p1)
        a, b = sorted(random.sample(range(size), 2))
        anak = [None] * size
        anak[a:b + 1] = p1[a:b + 1]
        sisa = [gen for gen in p2 if gen not in anak]
        ptr = 0
        for i in range(size):
            if anak[i] is None:
                anak[i] = sisa[ptr]
                ptr += 1
        return anak

    def mutasi_swap(individu):
        hasil = individu[:]
        if random.random() < mutasi_rate and len(hasil) >= 2:
            i, j = random.sample(range(len(hasil)), 2)
            hasil[i], hasil[j] = hasil[j], hasil[i]
        return hasil

    riwayat_best_fitness = []
    log_evolusi = []

    evaluasi_awal = [(hitung_rute(ind), ind) for ind in populasi]
    evaluasi_awal.sort(key=lambda x: x[0][0], reverse=True)
    (best_fit, best_biaya, best_blok), kromosom_terbaik = evaluasi_awal[0][0], evaluasi_awal[0][1][:]
    log_evolusi.append(f"Gen 1  : {best_blok} blok (Fitness: {best_fit:.4f})")

    for gen_ke in range(1, generasi + 1):
        evaluasi = [(hitung_rute(ind), ind) for ind in populasi]
        evaluasi.sort(key=lambda x: x[0][0], reverse=True)

        (fit_gen, biaya_gen, blok_gen), ind_gen = evaluasi[0]
        if fit_gen > best_fit:
            best_fit, best_biaya, best_blok = fit_gen, biaya_gen, blok_gen
            kromosom_terbaik = ind_gen[:]
            rute_sementara = " -> ".join([f"K{nomor_korban[i - 1]}" for i in kromosom_terbaik])
            log_evolusi.append(f"Gen {gen_ke:<2} : {best_blok} blok (Fitness: {best_fit:.4f}) | Rute: {rute_sementara}")

        riwayat_best_fitness.append(best_fit)
        populasi_baru = [evaluasi[0][1][:], evaluasi[1][1][:]]

        while len(populasi_baru) < pop_size:
            k1 = max(random.sample(evaluasi, min(3, len(evaluasi))), key=lambda x: x[0][0])[1]
            k2 = max(random.sample(evaluasi, min(3, len(evaluasi))), key=lambda x: x[0][0])[1]
            anak = order_crossover(k1, k2)
            anak = mutasi_swap(anak)
            populasi_baru.append(anak)

        populasi = populasi_baru

    urutan_final = [0] + kromosom_terbaik
    jalur_gabungan = []
    for idx in range(len(urutan_final) - 1):
        segmen = cache_jalur[(urutan_final[idx], urutan_final[idx + 1])]
        if idx > 0 and segmen:
            jalur_gabungan.extend(segmen[1:])
        else:
            jalur_gabungan.extend(segmen)

    waktu_ms = (time.perf_counter() - waktu_mulai) * 1000.0
    label_awal = " -> ".join([f"Korban {nomor_korban[i - 1]}" for i in kromosom_awal])
    label_opt = " -> ".join([f"Korban {nomor_korban[i - 1]}" for i in kromosom_terbaik])
    hemat_blok = blok_awal - best_blok
    persen_hemat = (hemat_blok / blok_awal * 100.0) if blok_awal > 0 else 0.0

    urutan_korban_terurut = [
        (urutan_ke, nomor_korban[gen - 1], titik_korban[gen - 1])
        for urutan_ke, gen in enumerate(kromosom_terbaik, start=1)
    ]

    return jalur_gabungan, {
        "nama_pos": nama_pos,
        "jumlah_korban": jumlah,
        "pakai_ga": True,
        "urutan_korban_terurut": urutan_korban_terurut,
        "label_awal": label_awal,
        "label_opt": label_opt,
        "blok_awal": blok_awal,
        "blok_opt": best_blok,
        "biaya_awal": biaya_awal,
        "biaya_opt": best_biaya,
        "hemat_blok": hemat_blok,
        "persen_hemat": persen_hemat,
        "best_fitness": best_fit,
        "riwayat_fitness": riwayat_best_fitness,
        "log_evolusi": log_evolusi,
        "waktu_ms": waktu_ms
    }


def simpan_grafik_ga(daftar_laporan_ga, generasi=40):
    if not MATPLOTLIB_TERSEDIA:
        return None
    kandidat_plot = [lap for lap in daftar_laporan_ga if lap["pakai_ga"]]
    if not kandidat_plot:
        return None

    base_dir = os.path.dirname(os.path.abspath(__file__))
    path_grafik = os.path.join(base_dir, "grafik_ga_case5.png")
    warna_garis = ["#0284c7", "#16a34a", "#dc2626", "#9333ea", "#ea580c"]

    plt.figure(figsize=(8.5, 4.5))
    for idx, lap in enumerate(kandidat_plot):
        plt.plot(
            range(1, generasi + 1),
            lap["riwayat_fitness"],
            label=f"{lap['nama_pos']} ({lap['jumlah_korban']} Korban | Hemat {lap['hemat_blok']} blok)",
            color=warna_garis[idx % len(warna_garis)],
            linewidth=2.2
        )

    plt.title("Konvergensi Genetic Algorithm Multi-Pos - Skenario 5 (UAS)")
    plt.xlabel("Generasi")
    plt.ylabel("Best Fitness (1000 / Total Biaya Hazard A*)")
    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.tight_layout()
    plt.savefig(path_grafik, dpi=150)
    plt.close()
    return path_grafik


# ==========================================
# BAGIAN 3: EKSEKUSI DATA SPASIAL & 5 SKENARIO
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

elif MODE in ["case5", "multikorban", "tsp", "ga"]:
    print(">>> MODE CASE 5 (UAS): MULTI-POS & MULTI-KORBAN ACAK + GENETIC ALGORITHM <<<")
    KONDISI_ZONA = [
        {**ZONA_TEMPLATE[0], "gel": 0.5, "arus": 0.3, "pad": 25},  # Zona 1: Hijau
        {**ZONA_TEMPLATE[1], "gel": 1.3, "arus": 0.6, "pad": 45},  # Zona 2 (Anak): Kuning -> Tutup
        {**ZONA_TEMPLATE[2], "gel": 3.1, "arus": 1.7, "pad": 35},  # Zona 3: Merah -> Tutup
        {**ZONA_TEMPLATE[3], "gel": 2.6, "arus": 1.4, "pad": 50},  # Zona 4: Merah -> Tutup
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

ADA_KORBAN = False
# Menyimpan data tiap korban: {"no": int, "koord": (x, z), "tag": str}
DAFTAR_KORBAN_DATA = []
DAFTAR_RUTE = []
MODE_CASE_5 = MODE in ["case5", "multikorban", "tsp", "ga"]

if MODE_CASE_5:
    ADA_KORBAN = True

    zona_rawan = [z for z in hasil_zona if z["skor"] >= 35]
    kandidat_zona = zona_rawan if len(zona_rawan) >= 2 else hasil_zona

    dua_zona_acak = random.sample(kandidat_zona, 2)
    zona_klaster_utama = dua_zona_acak[0]
    zona_sekunder = dua_zona_acak[1]
    pola_sebaran = [zona_klaster_utama] * 4 + [zona_sekunder]
    random.shuffle(pola_sebaran)

    titik_unik = []
    for z_target in pola_sebaran:
        percobaan = 0
        while True:
            percobaan += 1
            kx = max(155, min(445, z_target["x"] + random.randint(-6, 6)))
            kz = max(-345, min(-55, z_target["z"] + random.randint(14, 38)))
            jarak_min = 3.0 if percobaan < 80 else 1.5
            if all(math.hypot(kx - ux, kz - uz) >= jarak_min for ux, uz in titik_unik):
                titik_unik.append((kx, kz))
                break

    pos_penjaga = {"Pos Utama": (341, -271)}
    for h in hasil_zona:
        pos_penjaga[f"Pos {h['nama']}"] = (h["x"], h["z"])

    penugasan_pos = {nama: [] for nama in pos_penjaga}
    print(f"[ALERT] Darurat Multi-Korban Acak! Terdeteksi {len(titik_unik)} korban di perairan zona rawan:")
    for idx_k, koord_k in enumerate(titik_unik, start=1):
        pos_terdekat = min(
            pos_penjaga.keys(),
            key=lambda p: math.hypot(pos_penjaga[p][0] - koord_k[0], pos_penjaga[p][1] - koord_k[1])
        )
        penugasan_pos[pos_terdekat].append((idx_k, koord_k))
        print(f"  - Korban {idx_k} di {koord_k} -> Dialokasikan ke '{pos_terdekat}' {pos_penjaga[pos_terdekat]}")

    print("\n=== HASIL OPTIMASI GENETIC ALGORITHM PER POS (CASE 5) ===")
    laporan_semua_pos = []
    for nama_pos, list_korban_pos in penugasan_pos.items():
        if not list_korban_pos:
            continue

        jalur_pos, info_ga = optimasi_rute_pos(nama_pos, pos_penjaga[nama_pos], list_korban_pos, hasil_zona)
        laporan_semua_pos.append(info_ga)
        DAFTAR_RUTE.append({
            "pos": nama_pos,
            "jalur": jalur_pos,
            "korban": [item[1] for item in list_korban_pos],
            "info_ga": info_ga
        })

        for urutan_ke, no_k, koord_k in info_ga["urutan_korban_terurut"]:
            tag = f"[#{urutan_ke}] Korban {no_k}" if info_ga["pakai_ga"] else f"Korban {no_k}"
            DAFTAR_KORBAN_DATA.append({"no": no_k, "koord": koord_k, "tag": tag})

        if info_ga["pakai_ga"]:
            print(f"[{nama_pos}] ({info_ga['jumlah_korban']} Korban) -> Genetic Algorithm Aktif:")
            for baris_log in info_ga["log_evolusi"]:
                print(f"     * {baris_log}")
            print(f"   Urutan Tanpa GA   : {nama_pos} -> {info_ga['label_awal']}")
            print(f"   Urutan Optimal GA : {nama_pos} -> {info_ga['label_opt']}")
            print(f"   Jarak & Efisiensi : {info_ga['blok_awal']} blok -> {info_ga['blok_opt']} blok (Hemat {info_ga['hemat_blok']} blok / {info_ga['persen_hemat']:.1f}%)")
            print(f"   Best Fitness      : {info_ga['best_fitness']:.4f} | Waktu: {info_ga['waktu_ms']:.2f} ms")
        else:
            print(f"[{nama_pos}] (1 Korban) -> Direct A* Search:")
            print(f"   Rute Langsung     : {nama_pos} -> {info_ga['label_opt']} ({info_ga['blok_opt']} blok)")

    file_grafik = simpan_grafik_ga(laporan_semua_pos)
    if file_grafik:
        print(f"\n[REPORT] Grafik konvergensi GA disimpan di: {file_grafik}")
    print("===========================================================\n")

elif zona_kritis["skor"] < 35:
    ADA_KORBAN = False
    print("[INFO] Semua zona berstatus AMAN (Hijau). Tidak ada skenario korban terseret arus.")
else:
    ADA_KORBAN = True
    korban_x = zona_kritis["x"] + random.randint(-4, 4)
    korban_z = zona_kritis["z"] + random.randint(20, 30) 
    KORBAN = (korban_x, korban_z)
    DAFTAR_KORBAN_DATA = [{"no": 1, "koord": KORBAN, "tag": "Korban 1"}]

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
    if jalur_astar:
        DAFTAR_RUTE.append({
            "pos": pos_terpilih,
            "jalur": jalur_astar,
            "korban": [KORBAN],
            "info_ga": None
        })


# ==========================================
# BAGIAN 4: MINECRAFT ADAPTER & RCON (DRAF 2)
# ==========================================
WOOL = {"Hijau": "lime_wool", "Kuning": "yellow_wool", "Merah": "red_wool"}

class AdapterMinecraft:
    def __init__(self, mcr):
        self.mcr = mcr

    def bersihkan_area_simulasi(self):
        self.mcr.command("execute in minecraft:overworld run gamerule sendCommandFeedback false")
        print("Membersihkan sisa jalur, pelampung FOL, dan agen SAR sebelumnya...")
        self.mcr.command("kill @e[tag=tim_sar]")
        for x_start in range(150, 450, 100):
            x_end = min(x_start + 99, 450)
            for z_start in range(-350, -50, 100):
                z_end = min(z_start + 99, -50)
                self.mcr.command(f"fill {x_start} 63 {z_start} {x_end} 63 {z_end} air replace light_blue_wool")
                self.mcr.command(f"fill {x_start} 63 {z_start} {x_end} 63 {z_end} air replace black_wool")
                self.mcr.command(f"fill {x_start} 63 {z_start} {x_end} 63 {z_end} air replace lime_wool")
                self.mcr.command(f"fill {x_start} 63 {z_start} {x_end} 63 {z_end} air replace red_concrete")
                self.mcr.command(f"fill {x_start} 63 {z_start} {x_end} 63 {z_end} air replace yellow_concrete")

    def atur_bossbar_status(self, zona_tertinggi, jumlah_tutup):
        skor = zona_tertinggi["skor"]
        level = zona_tertinggi["level"].upper()
        warna_bar = "green" if level == "HIJAU" else ("yellow" if level == "KUNING" else "red")
        teks = f"SMART BEACH AI | Risiko Puncak: {skor:.1f} ({level}) | Zona Ditutup: {jumlah_tutup}/4"

        self.mcr.command('bossbar add smartbeach:hud {"text":"SMART BEACH AI","color":"aqua"}')
        self.mcr.command("bossbar set smartbeach:hud players @a")
        self.mcr.command("bossbar set smartbeach:hud visible true")
        self.mcr.command("bossbar set smartbeach:hud style notched_10")
        self.mcr.command(f"bossbar set smartbeach:hud color {warna_bar}")
        self.mcr.command("bossbar set smartbeach:hud max 100")
        self.mcr.command(f"bossbar set smartbeach:hud value {int(round(skor))}")
        self.mcr.command(f'bossbar set smartbeach:hud name {{"text":"{teks}", "color":"{warna_bar}", "bold":true}}')

    def update_bossbar_sar(self, selamat, total):
        warna_bar = "green" if selamat >= total else "blue"
        if selamat >= total:
            teks = f"OPERASI SAR SELESAI | Terselamatkan: {selamat}/{total} Korban (100%)"
        else:
            teks = f"OPERASI SAR AKTIF | Terselamatkan: {selamat}/{total} Korban"

        self.mcr.command(f"bossbar set smartbeach:hud color {warna_bar}")
        self.mcr.command(f"bossbar set smartbeach:hud max {max(1, total)}")
        self.mcr.command(f"bossbar set smartbeach:hud value {selamat}")
        self.mcr.command(f'bossbar set smartbeach:hud name {{"text":"{teks}", "color":"{warna_bar}", "bold":true}}')

    def atur_cuaca(self, badai_ekstrem):
        if badai_ekstrem:
            print(">>> [PERINGATAN] Seluruh zona MERAH! Memicu badai petir (Thunderstorm) di Minecraft! <<<")
            self.mcr.command("weather thunder")
        else:
            print(">>> [INFO] Setidaknya ada 1 zona aman/waspada. Mengubah cuaca menjadi cerah. <<<")
            self.mcr.command("weather clear")

    def pasang_bendera_dan_pelampung_fol(self, hasil):
        print("Memasang bendera Fuzzy & pelampung zona terlarang FOL di laut...")
        zona_tertutup = []
        
        for h in hasil:
            x, y, z = h["x"], h["y"], h["z"]
            self.mcr.command(f"setblock {x+1} {y+1} {z} air")
            self.mcr.command(f"setblock {x+1} {y+2} {z} air")
            for ketinggian in range(5):
                self.mcr.command(f"setblock {x} {y + ketinggian} {z} oak_fence")
            self.mcr.command(f"setblock {x} {y + 5} {z} {WOOL[h['level']]}")
            
            if h["tutup"]:
                zona_tertutup.append(h["nama"])
                self.mcr.command(f'tellraw @a {{"text":"[Smart Beach AI] {h["nama"]} DITUTUP (Skor: {h["skor"]:.1f})", "color":"red"}}')

                # Pasang pelampung pembatas FOL di area perairan zona yang ditutup
                blok_pelampung = "red_concrete" if h["level"] == "Merah" else "yellow_concrete"
                warna_partikel = "1 0 0" if h["level"] == "Merah" else "1 0.85 0"
                for dx in (-6, 0, 6):
                    for dz in (10, 20):
                        px, pz = x + dx, z + dz
                        self.mcr.command(f"setblock {px} 63 {pz} {blok_pelampung}")
                        self.mcr.command(f"particle minecraft:dust {warna_partikel} 1.8 {px} 64.2 {pz} 0.4 0.3 0.4 0 12 force")

        # Pengumuman 2 baris compact di tengah layar (3.75 detik)
        self.mcr.command("title @a times 10 50 15")

        if len(zona_tertutup) == 0:
            judul = '{"text":"PANTAI AMAN", "color":"green", "bold":true}'
            sub_judul = '{"text":"Seluruh Zona Berstatus Hijau", "color":"yellow"}'
        elif len(zona_tertutup) == 4:
            judul = '{"text":"BADAI EKSTREM!", "color":"dark_red", "bold":true}'
            sub_judul = '{"text":"Semua Zona Ditutup - Gelombang Tinggi", "color":"yellow"}'
        else:
            if len(zona_tertutup) == 1:
                nama_gabungan = zona_tertutup[0]
            else:
                nama_gabungan = ", ".join(zona_tertutup[:-1]) + " & " + zona_tertutup[-1]
            judul = '{"text":"ZONA DITUTUP!", "color":"red", "bold":true}'
            sub_judul = f'{{"text":"{nama_gabungan} (Harap Hindari Area Ini)", "color":"yellow"}}'

        self.mcr.command(f"title @a subtitle {sub_judul}")
        self.mcr.command(f"title @a title {judul}")
        return len(zona_tertutup)

    def spawn_pengunjung(self, hasil, ada_korban, daftar_korban_data):
        print("Mendatangkan pengunjung & menandai posisi korban...")
        self.mcr.command("execute positioned 270 63 -220 run kill @e[type=villager,distance=..150]")
        
        if ada_korban and daftar_korban_data:
            for item in daftar_korban_data:
                kx, kz = item["koord"]
                no_k = item["no"]
                nama_tag = item["tag"]
                self.mcr.command(f"setblock {kx} 63 {kz} black_wool")
                self.mcr.command(
                    f"summon villager {kx} 64 {kz} "
                    f"{{CustomName:'\"{nama_tag}\"', CustomNameVisible:1b, Tags:[\"korban_sba\", \"korban_{no_k}\"]}}"
                )
        
        for h in hasil:
            jumlah_npc = h["pad"] // 5
            for _ in range(jumlah_npc):
                acak_x = h["x"] + random.randint(-6, 6)
                acak_z = h["z"] + random.randint(5, 12)
                self.mcr.command(f"summon villager {acak_x} {h['y'] + 1} {acak_z}") 

    def jalankan_simulasi_penyelamatan(self, daftar_rute, daftar_korban_data, is_case_5=False):
        total_korban = len(daftar_korban_data)
        korban_selamat = 0
        self.update_bossbar_sar(korban_selamat, total_korban)

        peta_korban_koord = {item["koord"]: item for item in daftar_korban_data}
        korban_sudah_diselamatkan = set()
        jeda_blok = 0.08 if is_case_5 else 0.04

        print(f"Memulai pergerakan agen Tim SAR ({len(daftar_rute)} pos merespons)...")

        for rute in daftar_rute:
            nama_pos = rute["pos"]
            jalur = rute["jalur"]
            info_ga = rute["info_ga"]

            if info_ga and info_ga["pakai_ga"]:
                pesan = (
                    f"[GA Multi-Pos] {nama_pos} meluncur: {info_ga['label_opt']} "
                    f"({info_ga['blok_opt']} blok | Hemat {info_ga['hemat_blok']} blok)"
                )
            elif info_ga:
                pesan = f"[A* Respon] {nama_pos} meluncur: {info_ga['label_opt']} ({len(jalur)-1} blok)"
            else:
                pesan = f"[A* Respon] {nama_pos} meluncur menuju korban ({len(jalur)-1} blok)"

            self.mcr.command(f'tellraw @a {{"text":"{pesan}", "color":"aqua"}}')
            print(f"  -> {nama_pos} bergerak menyusuri {len(jalur) - 1} blok...")

            # Summon agen Tim SAR di titik awal pos
            start_x, start_z = jalur[0]
            self.mcr.command("kill @e[tag=tim_sar]")
            self.mcr.command(
                f"summon armor_stand {start_x} 64 {start_z} "
                f"{{CustomName:'\"Tim SAR\"', CustomNameVisible:1b, NoGravity:1b, ShowArms:1b, Tags:[\"tim_sar\"], "
                f"ArmorItems:[{{}},{{}},{{id:\"minecraft:leather_chestplate\",count:1}},{{id:\"minecraft:golden_helmet\",count:1}}]}}"
            )

            total_langkah = max(1, len(jalur) - 1)
            for idx, (x, z) in enumerate(jalur):
                # Gerakkan agen Tim SAR mengikuti langkah rute
                self.mcr.command(f"tp @e[tag=tim_sar] {x} 64 {z}")

                if (x, z) in peta_korban_koord and (x, z) not in korban_sudah_diselamatkan:
                    korban_sudah_diselamatkan.add((x, z))
                    info_k = peta_korban_koord[(x, z)]
                    no_k = info_k["no"]

                    # Ubah alas menjadi hijau (lime_wool) & perbarui status nama Villager
                    self.mcr.command(f"setblock {x} 63 {z} lime_wool")
                    self.mcr.command(
                        f"execute as @e[tag=korban_{no_k},limit=1] run data merge entity @s "
                        f"{{CustomName:'\"[✔ SELAMAT] Korban {no_k}\"'}}"
                    )
                    self.mcr.command(f"particle minecraft:happy_villager {x} 65.2 {z} 0.4 0.4 0.4 0 15 force")
                    self.mcr.command("execute as @a at @s run playsound minecraft:block.note_block.bell master @s ~ ~ ~ 1.0 1.5")

                    korban_selamat += 1
                    self.update_bossbar_sar(korban_selamat, total_korban)
                elif (x, z) not in peta_korban_koord:
                    self.mcr.command(f"setblock {x} 63 {z} light_blue_wool")
                    pitch = round(0.8 + (idx / total_langkah) * 1.0, 2)
                    self.mcr.command(f"execute as @a at @s run playsound minecraft:block.note_block.pling master @s ~ ~ ~ 0.8 {pitch}")

                time.sleep(jeda_blok)

            time.sleep(0.35)
            self.mcr.command("kill @e[tag=tim_sar]")


# ==========================================
# EKSEKUSI MAIN SCRIPT
# ==========================================
if __name__ == "__main__":
    print("Memulai Skrip Smart Beach AI (Draf 2)...")
    try:
        with MCRcon("127.0.0.1", "rahasia123", 25575, timeout=10) as mcr:
            mc = AdapterMinecraft(mcr)
            
            mc.bersihkan_area_simulasi() 
            mc.atur_cuaca(SEMUA_MERAH) 
            jumlah_zona_tutup = mc.pasang_bendera_dan_pelampung_fol(hasil_zona)
            mc.atur_bossbar_status(zona_kritis, jumlah_zona_tutup)

            print("Menunggu pengumuman skenario selesai tampil (4 detik)...")
            time.sleep(4.0)

            mc.spawn_pengunjung(hasil_zona, ADA_KORBAN, DAFTAR_KORBAN_DATA) 
            
            if DAFTAR_RUTE:
                mc.jalankan_simulasi_penyelamatan(DAFTAR_RUTE, DAFTAR_KORBAN_DATA, MODE_CASE_5)
            elif ADA_KORBAN and not DAFTAR_RUTE:
                print("Gagal menemukan jalur! Area korban di luar jangkauan scan peta.")
                
            print("\n>>> DEMO SELESAI DIEKSEKUSI! Silakan cek di dalam game. <<<")
    except Exception as e:
        print(f"\n[ERROR] Gagal terhubung atau terjadi kesalahan! Error: {e}")