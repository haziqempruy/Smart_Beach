from mcrcon import MCRcon

# Konfigurasi ini harus sama persis dengan yang ada di server.properties
SERVER_IP = "127.0.0.1" 
RCON_PASSWORD = "rahasia123"
RCON_PORT = 25575 

def tes_koneksi():
    print("Mencoba terhubung ke server Minecraft...")
    try:
        # Membuka koneksi RCON
        with MCRcon(SERVER_IP, RCON_PASSWORD, RCON_PORT) as mcr:
            print("Berhasil terhubung!")
            
            # 1. Kirim pesan ke kolom chat (semua pemain akan melihatnya)
            respons_chat = mcr.command("say Halo dari Python! Sistem RCON aktif.")
            print(f"Server membalas: {respons_chat}")
            
            # 2. Munculkan blok wool biru (A*) di dekat titik spawn dunia
            # Tanda ~ ~2 ~ artinya memunculkan blok di koordinat relatif (2 blok di atas command dijalankan)
            # Namun karena dieksekusi via console, kita pakai koordinat absolut (contoh: 0 100 0)
            # Nanti koordinat ini diganti dengan variabel OX, OY, OZ dari kode AI kita
            respons_blok = mcr.command("setblock 0 100 0 light_blue_wool")
            print(f"Server membalas: {respons_blok}")
            
    except Exception as e:
        print(f"Gagal terhubung. Pastikan server menyala dan password benar. Error: {e}")

if __name__ == "__main__":
    tes_koneksi()