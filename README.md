# 2B Çarpışma Tespiti Motoru

2B uzayda **daire** ve **eksen-hizalı dikdörtgen (AABB)** nesneleri arasında
çarpışma tespiti yapan, nesne yönelimli bir motor. Proje; C++ ve Python
implementasyonlarının çalışma süresi, bellek kullanımı, ölçeklenebilirlik ve
bellek yönetimi açısından karşılaştırılmasını hedefler.

- **Dil çifti:** C++ ↔ Python
- **Nesne sayıları:** 1.000 – 1.000.000
- **İki mod:** saf O(N²) brute force ve spatial hash (grid) broad phase

## Durum

| Bileşen | Durum |
|---|---|
| C++ çekirdek (Shape / Circle / Rectangle) | ✅ tamam |
| Spatial hash broad phase | ✅ tamam |
| Brute force referans algoritması | ✅ tamam |
| Benchmark + CSV çıktısı | ✅ tamam |
| Birim / doğruluk testleri | ✅ tamam |
| ASan + UBSan doğrulaması | ✅ temiz |
| Hücre boyutu taraması | ✅ tamam |
| Grafikler + HTML dashboard | ✅ tamam |
| SDL2 canlı animasyon | ✅ tamam |
| Python implementasyonu | ⬜ sırada |
| Rapor (UML, pseudocode) | ⬜ sırada |

## Klasör yapısı

```
OOP/
├── cpp/
│   ├── include/collision/   # aabb, shape, circle, rectangle, spatial_hash,
│   │                        # collision_engine, world
│   ├── src/                 # .cpp implementasyonları
│   ├── app/benchmark.cpp    # ölçüm aracı (CLI)
│   ├── app/animate.cpp      # SDL2 canlı animasyon görüntüleyici
│   ├── tests/               # doğruluk testleri
│   ├── Makefile
│   ├── CMakeLists.txt
│   └── run_benchmarks.sh    # N taraması → measurements/cpp_results.csv
├── python/                  # Python implementasyonu (sırada)
├── measurements/            # cpp_results.csv, cell_sweep.csv
├── data/                    # paylaşılan sahne dosyaları (CDW1)
└── report/                  # plot_results.py, figures/, UML, pseudocode
```

## Sınıf tasarımı

```
              ┌──────────────────────────────┐
              │      «abstract» Shape        │
              ├──────────────────────────────┤
              │ - id: int                    │
              │ - x, y: double               │
              │ + aabb(): AABB               │  ← saf sanal
              │ + intersects(Shape&): bool   │  ← saf sanal (double dispatch)
              │ + intersectsCircle(Circle&)  │  ← saf sanal
              │ + intersectsRectangle(Rect&) │  ← saf sanal
              └───────────────┬──────────────┘
                              │
              ┌───────────────┴───────────────┐
              │                               │
      ┌───────────────┐               ┌──────────────────┐
      │    Circle     │               │    Rectangle     │
      ├───────────────┤               ├──────────────────┤
      │ - radius      │               │ - width, height  │
      └───────────────┘               └──────────────────┘

┌────────────────────────┐        ┌──────────────────────────────┐
│      SpatialHash       │        │       CollisionEngine        │
├────────────────────────┤        ├──────────────────────────────┤
│ - cellSize: double     │        │ - shapes: vector<unique_ptr> │
│ - cells: map<uint64,   │◄───────┤ - hash: SpatialHash          │
│          vector<int>>  │  composition                          │
│ + insert(AABB, int)    │        │ + addShape(...)              │
│ + bucket(uint64)       │        │ + forEachBruteForce(...)     │
└────────────────────────┘        │ + forEachBroadPhase(...)     │
                                  └──────────────────────────────┘
```

OOP kriterleri:

| Kriter | Nerede |
|---|---|
| Soyut sınıf | `Shape` (saf sanal `aabb`, `intersects*`) |
| Kalıtım | `Circle`, `Rectangle` → `Shape` |
| Sanal fonksiyon / polimorfizm | `Shape::intersects` + overload'lar |
| Encapsulation | `id_`, `x_`, `y_`, `radius_`, `width_` protected/private |
| Composition | `CollisionEngine` → `SpatialHash` |
| Bellek yönetimi | `std::unique_ptr<Shape>` sahipliği |

### Double dispatch

Visitor pattern'a girmeden, tek sanal çağrı ile doğru çifti bulmak için
overload tabanlı double dispatch kullanılır:

```cpp
// Circle::intersects(const Shape& other)
return other.intersectsCircle(*this);

// Rectangle::intersects(const Shape& other)
return other.intersectsRectangle(*this);
```

Böylece `a.intersects(b)` çağrısı, `a` ve `b`'nin dinamik tiplerine göre
`Circle×Circle`, `Circle×Rectangle`, `Rectangle×Rectangle` testlerinden
doğru olanına yönlenir.

## Algoritma

### Narrow phase

Kenar/köşe teması **çarpışma sayılır** (`<=`).

- **Daire–daire:** `(dx² + dy²) <= (r1 + r2)²`
- **Dikdörtgen–dikdörtgen:** iki eksende AABB örtüşmesi
- **Daire–dikdörtgen:** daire merkezinin dikdörtgene en yakın noktası
  (`std::clamp`) ile merkez arasındaki uzaklık `<= r`

### Broad phase (spatial hash)

1. Her nesnenin AABB'si, kapsadığı tüm hücrelere `id` olarak yazılır.
2. Her nesne için kendi hücreleri taranır; yalnızca `j > i` olan adaylar
   test edilir (her sırasız çift bir kez).
3. Aynı aday birden çok hücrede görünebildiği için `stamps_` dizisiyle
   tekilleştirilir (kare başına ek bellek yok).

AABB'leri kesişen iki nesne mutlaka en az bir ortak hücreye düştüğünden
yöntem **yanlış negatif üretmez**.

Varsayılanlar:

- `cellSize = 16.0` — `measurements/cell_sweep.csv`'deki taramaya göre bu
  seyrek sahnede en iyi nokta (bkz. "Hücre boyutu taraması").
- dünya kenarı `10 * sqrt(N)` → nesne yoğunluğu N ile yaklaşık sabit kalır,
  böylece ölçekleme karşılaştırması dünya boyutundan etkilenmez.
- nesnelerin %50'si daire (yarıçap 0,5–2), %50'si kare (kenar 0,5–3).

## Derleme

```bash
cd OOP/cpp
make -j"$(nproc)"        # bench + tests (+ animate, SDL2 varsa)
make test                # doğruluk testleri
```

CMake ile:

```bash
cmake -S OOP/cpp -B OOP/cpp/build-cmake -DCMAKE_BUILD_TYPE=Release
cmake --build OOP/cpp/build-cmake -j
ctest --test-dir OOP/cpp/build-cmake
```

Derleme bayrakları: `g++ -O3 -march=native -std=c++17 -Wall -Wextra -Wpedantic`

## Kullanım

```bash
# Tek çalıştırma, iki mod
./build/collision_bench --n 10000 --mode both --repeat 3

# Sadece spatial hash, 1 milyon nesne
./build/collision_bench --n 1000000 --mode hash --repeat 3

# Brute force ile hash'i karşılaştır (doğruluk kontrolü)
./build/collision_bench --n 10000 --mode both --verify

# Hücre boyutunu değiştir
./build/collision_bench --n 100000 --mode hash --cell 8 --repeat 5

# CSV'ye satır ekle
./build/collision_bench --n 100000 --mode hash --csv ../measurements/cpp_results.csv

# Python ile aynı sahneyi kullanmak için dışa aktar
./build/collision_bench --n 100000 --mode hash --export ../data/world_100000.bin
```

Tüm N taraması:

```bash
cd OOP
REPEAT=5 BRUTE_MAX=10000 ./cpp/run_benchmarks.sh
# → measurements/cpp_results.csv
```

`BRUTE_MAX` üstündeki N'lerde O(N²) çalıştırılmaz; süre O(N²) ölçeklemesinden
ekstrapole edilir. 1M nesnede tek bir brute force turu yaklaşık 63 dakika
sürdüğü için bu bilinçli bir sınırdır. 100.000 nesne ise tek seferlik olarak
gerçekten ölçülmüştür (37,62 s); 500k ve 1M bu ölçülen noktadan ekstrapole
edilir.

### CDW1 sahne formatı

Python implementasyonunun **birebir aynı** girdiyi kullanabilmesi için ikili
format:

```
char magic[4] = "CDW1"
uint32 count
per shape:
  uint8  type      # 0 = circle, 1 = rectangle
  uint8  pad[3]
  double a, b, c, d
    circle: x, y, radius, 0
    rect:   x, y, width, height
```

Küçük-endian, IEEE-754 double. `id` = kayıt sırası.

## Test ve doğrulama

```bash
make test
```

- Daire–daire, dikdörtgen–dikdörtgen, daire–dikdörtgen geometri testleri
  (temas, iç içe geçme, ıskalama).
- Spatial hash hücre yerleşimi ve negatif koordinat anahtarları.
- Üç farklı seed ve yoğun bir sahne için **brute force ile hash'in ürettiği
  çift kümelerinin birebir eşitliği**.
- 1.000 / 10.000 / 50.000 nesne × 4 seed ile `--verify`: 12/12 eşleşme.

Bellek güvenliği:

```bash
make clean
make CXXFLAGS="-O1 -g -std=c++17 -Wall -Wextra \
  -fsanitize=address,undefined -fno-omit-frame-pointer"
ASAN_OPTIONS=detect_leaks=1 ./build/collision_tests
```

ASan + UBSan ilk turda gerçek bir tanımsız davranış yakaladı: negatif hücre
koordinatında `int64 << 32`. Anahtar `uint64_t`'ye taşındı ve negatif
koordinat testi eklendi; güncel durumda sanitizer çıktısı temiz.

## Ölçüm sonuçları (C++)

Ortam:

- CPU: 12th Gen Intel Core i5-12450H (8 çekirdek / 12 iş parçacığı)
- RAM: 7,5 GiB
- OS: Omarchy / Linux 7.2.14 x86_64
- Derleyici: g++ (GCC) 16.2.1, `-O3 -march=native`
- `cellSize = 16`, dünya = `10*sqrt(N)`, seed = 12345, 5 tekrar ortalaması

| N | C++ brute (s) | C++ hash (s) | Hash hızlanması | Aday testi (brute → hash) | Hash tepe RSS |
|---:|---:|---:|---:|---:|---:|
| 1.000 | 0,001562 | 0,000209 | 7,5× | 499.500 → 1.844 (271×) | 4,0 MB |
| 10.000 | 0,310523 | 0,001454 | 213,6× | 49.995.000 → 20.534 (2.435×) | 5,1 MB |
| 100.000 | 37,624 | 0,021950 | 1.714× | 4.999.950.000 → 205.139 (24.373×) | 15,2 MB |
| 500.000 | — (≈941) | 0,205947 | ≈4.567× | 124.999.750.000 → 1.025.563 (121.884×) | 59,8 MB |
| 1.000.000 | — (≈3.762) | 0,498267 | ≈7.551× | 499.999.500.000 → 2.056.595 (243.119×) | 115,7 MB |

100.000 brute force değeri ölçülmüştür (tek tur). 500k–1M değerleri bu ölçülen
noktadan O(N²) ölçeklemesiyle ekstrapoledir; 100k'da ölçülen 37,6 s, eski
ekstrapolasyonun (31,1 s) önbellek etkileri yüzünden iyimser kaldığını
gösteriyor. Ham veriler: `measurements/cpp_results.csv`.

Gözlemler:

- Hash modu 1M nesnede ~0,5 s; brute force aynı boyutta ekstrapolasyonla
  ~63 dakika. Hızlanma N ile büyüyor.
- Aday testi azaltma oranı da N ile büyüyor: 1M'de 500 milyar çift yerine
  ~2 milyon narrow-phase testi.
- Hash'in bellek maliyeti N ile doğrusal artıyor (hücre başına `vector`
  ve `unordered_map` yükü). 1M için ~116 MB.
- Brute force bellek açısından hafif (yalnızca şekiller), ama CPU'da
  ölçeklenmiyor.

### Hücre boyutu taraması

Aynı sahne, yalnızca `cellSize` değişiyor (`measurements/cell_sweep.csv`):

**N = 100.000**

| Hücre | Süre | Aday testi | Tepe RSS |
|---:|---:|---:|---:|
| 1 | 350,8 ms | 14.243 | 100,9 MB |
| 2 | 124,4 ms | 19.911 | 45,3 MB |
| 4 | 54,4 ms | 34.391 | 28,0 MB |
| 8 | 29,9 ms | 75.804 | 19,7 MB |
| **16** | **23,0 ms** | 205.139 | 15,2 MB |
| 32 | 26,3 ms | 654.489 | 13,6 MB |

**N = 1.000.000**

| Hücre | Süre | Aday testi | Tepe RSS |
|---:|---:|---:|---:|
| 4 | 912,6 ms | 344.938 | 243,7 MB |
| 8 | 564,8 ms | 754.760 | 161,3 MB |
| **16** | **497,9 ms** | 2.056.595 | 115,7 MB |
| 32 | 646,9 ms | 6.564.475 | 99,7 MB |
| 64 | 1.209,2 ms | 23.237.966 | 93,4 MB |

Yorum: Küçük hücreler aday sayısını düşürüyor ama hash tablosunda çok daha
fazla boş hücre ve `vector` nesnesi oluşturuyor. Bu seyrek sahnede 16, hem
süre hem bellek açısından en iyi denge; 32'den sonra aday patlaması süreyi
tekrar yükseltiyor. Literatürdeki "hücre ≈ nesne boyutunun 2–4 katı" kuralı
yoğun sahneler için geçerli; bizim sabit ama düşük yoğunluklu sahnemizde
optimum daha büyük hücreye kayıyor.

## Görselleştirme

Ölçümlerden yayın kalitesinde grafikler ve tek sayfalık bir HTML dashboard
üretilir. **matplotlib/numpy gerekmez**; betik yalnızca Python standart
kütüphanesiyle SVG yazar, PNG'ye çevirmek için `rsvg-convert`, özet montaj
için ImageMagick kullanır.

```bash
cd OOP
python3 report/plot_results.py
```

Çıktılar `report/figures/` altına yazılır:

| Dosya | İçerik |
|---|---|
| `fig1_time_vs_n` | Süre–N, log-log (brute ölçülen + ekstrapolasyon, hash) |
| `fig2_memory_vs_n` | Tepe RSS–N |
| `fig3_speedup_vs_n` | Hash'in brute force'a göre hızlanması |
| `fig4_candidates_vs_n` | Narrow-phase aday çift sayısı |
| `fig5_cell_time` | Hücre boyutu → süre (100k ve 1M) |
| `fig6_cell_memory` | Hücre boyutu → bellek (100k ve 1M) |
| `fig7_literature` | Literatürle hızlanma oranı karşılaştırması |
| `overview.png` | İlk dört grafiğin 2×2 özeti |
| `dashboard.html` | Tüm grafikler + öne çıkan metrikler (tek dosya) |

Her şekil hem `.svg` (vektör, rapora gömülebilir) hem `.png` (1600 px) olarak
üretilir. `dashboard.html` SVG'leri satır içine gömer, yani tek başına
taşınabilir. Sayı biçimi Türkçe (binlik nokta, ondalık virgül).

### Canlı animasyon (SDL2)

Statik benchmark sahnelerinin yanında, aynı `Shape` / `CollisionEngine`
sınıflarını kullanan hareketli bir görüntüleyici var. Şekiller dünya
sınırlarından ve birbirlerinden sekerek hareket eder; her karede geniş faz
yeniden kurulur ve çarpışan nesneler turuncu parlar. HUD'da mod, FPS, kare
süresi, çarpışma sayısı ve aday testi sayısı canlı görünür.

Gereksinimler: `sdl2`, `sdl2_ttf` (Arch: `pacman -S sdl2 sdl2_ttf`).

```bash
cd OOP/cpp
make animate
./build/collision_animate --n 400
```

Kontroller: `Boşluk` duraklat · `H` hash/brute geçişi · `G` ızgara ·
`R` sahneyi yenile · `Esc` çık.

Örnek seçenekler:

```bash
# 1000 nesne, brute force ile başla
./build/collision_animate --n 1000 --mode brute

# Farklı hücre boyutu ve dünya
./build/collision_animate --n 800 --cell 40 --world 2000x1250

# Pencere açmadan 240 kare simüle et ve son kareyi kaydet (BMP)
./build/collision_animate --n 400 --frames 240 \
    --shot /tmp/anim.bmp --headless
```

`--headless` SDL'nin dummy video sürücüsünü kullanır; ekran olmadan kare
üretmek için. `--shot` BMP yazar; PNG'ye çevirmek için
`magick anim.bmp anim.png`.

Ekran görüntüleri: `report/figures/animation_hash.png` (spatial hash) ve
`report/figures/animation_brute.png` (brute force). İkisi de aynı sahnede
400 nesne; HUD'daki `aday` satırı farkı doğrudan gösterir
(hash ~674, brute 79.800).

CMake ile:

```bash
cmake -S OOP/cpp -B OOP/cpp/build-cmake -DCMAKE_BUILD_TYPE=Release
cmake --build OOP/cpp/build-cmake -j
# SDL2 bulunamazsa collision_animate hedefi atlanır
```

## Literatür karşılaştırması

Aşağıdaki çalışmalar farklı dil, donanım, yoğunluk ve nesne boyutları
kullanıyor. Mutlak milisaniyeler doğrudan kıyaslanamaz; **hızlanma oranı,
aday azaltma oranı ve ölçekleme eğilimi** kıyaslanabilir.

| Kaynak | Ortam | N | Brute force | Spatial hash | Hızlanma |
|---|---|---:|---:|---:|---:|
| Bu proje | C++ / i5-12450H | 1.000 | 1,56 ms | 0,21 ms | 7,5× |
| Shendriks (2026) | C# .NET 10 / i7-12700H | 1.000 | 1,88 ms | 0,39 ms | 4,8× |
| Bu proje | C++ / i5-12450H | 10.000 | 310,5 ms | 1,45 ms | 213,6× |
| Raduacg (Godot) | GDScript | 10.000 | ~1.500 ms | 8–15 ms | ~100–187× |
| CST Solution (2026) | JS / Node 23, Apple M3 | 10.000 | 52,4 ms | 0,89 ms | ~59× |
| Bu proje | C++ / i5-12450H | 20.000 | 1.342 ms | 3,30 ms | 406× |
| m2-md (2026) | TypeScript | 20.000 | 199.990.000 aday | 14.323 aday | 13.963× az aday |
| Bu proje (hücre 8) | C++ / i5-12450H | 20.000 | 199.990.000 aday | 15.035 aday | 13.302× az aday |

- **Shendriks** ile aynı sınıf donanımda (i7-12700H vs i5-12450H) brute force
  süresi %17 içinde: 1,88 ms vs 1,56 ms. Bu, ölçüm düzeneğimizin makul
  olduğunun iyi bir göstergesi. Hash tarafındaki fark sahne yoğunluğundan
  (onların 640×360 dünyasında 32×32 kutular çok daha sık) kaynaklanıyor.
- **m2-md** ile hücre/nesne oranı eşitlendiğinde aday azaltma neredeyse
  birebir: 14.323 vs 15.035 aday (20.000 nesne). Bu, broad-phase'in
  "hiçbir gerçek çarpışmayı kaçırmama" özelliğinin bağımsız bir doğrulaması.
- **CST Solution** yoğun sahnede (10.000 nesnede 3.238 gerçek çakışma)
  hücre 16 ile 12.678 aday testi raporluyor; bizim seyrek sahnemizde 842
  çakışma için 20.534 aday çıkıyor. Hücreyi 4'e indirince bizde de
  aday/çakışma oranı 4,1'e düşüyor (3.437 / 842) ve onların 3,9 oranına
  yaklaşıyor; ancak hash tablosu maliyeti süreyi iki katına çıkarıyor.
  Yani "daha küçük hücre = daha iyi" değil; yoğunluğa göre denge gerekiyor.
- **CST Solution**'ın hücre boyutu taraması da bizimkiyle aynı yönü
  gösteriyor: çok küçük hücrelerde hash yükü, çok büyük hücrelerde aday
  patlaması. Onların yoğun sahnesinde optimum 2–4× nesne boyu; bizim seyrek
  sahnemizde 16.

Kaynaklar:

- S. Hendriks, "Shmup Devlog #3 — Collisions", 2026.
  <https://shendriks.dev/devlog/2d-shmup/0003-collisions>
- Raduacg, "Broadphase Collision (Spatial Hashing)", game-mechanics-optimizations.
  <https://github.com/raduacg/game-mechanics-optimizations>
- m2-md, "Shaking Hands with Everyone — Broad-Phase Collision & Spatial Hashing".
  <https://github.com/m2-md/broad-phase-collision-spatial-hash>
- CST Solution, "At how many objects does naive collision detection break?", 2026.
  <https://cstsolution.com/blog/collision-broadphase>
- J. Bruce, "Broad-Phase Collision Detection with CUDA", CMU thesis, Bölüm 3.
  <https://cs.cmu.edu/~jbruce/thesis/chapters/thesis-ch03.pdf>

## Deney planı (tam tablo)

| N | C++ (bf) | C++ (hash) | Py (bf) | Py (hash) | C++ bellek | Py bellek |
|---:|---:|---:|---:|---:|---:|---:|
| 1.000 | | | | | | |
| 10.000 | | | | | | |
| 100.000 | | | | | | |
| 500.000 | | | | | | |
| 1.000.000 | | | | | | |

Python tarafı eklendiğinde aynı `data/*.bin` sahneleri okunacak; böylece
iki dil birebir aynı girdiyle karşılaştırılacak. Python'da ilk çalıştırma
(import / warm-up) ayrı raporlanacak.

## Sıradaki adımlar

1. Python implementasyonu (`python/`): aynı sınıf hiyerarşisi, aynı CDW1
   okuyucu, `time.perf_counter` + `tracemalloc` / `psutil` ölçümleri.
2. Aynı N seti ve `cellSize = 16` için Python taraması →
   `measurements/python_results.csv`.
3. Grafiklere Python eğrilerini ekle (süre–N, bellek–N, C++/Python oranı).
4. Rapor: UML (PlantUML), pseudocode, ölçüm ortamı ve yorumlar.
5. Excel kaydı: grup üyeleri + dil çifti + proje adı.
