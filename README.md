# 2B Çarpışma Tespiti Motoru

2B uzayda **daire** ve **eksen-hizalı dikdörtgen (AABB)** nesneleri arasında
çarpışma tespiti yapan, nesne yönelimli bir motor. Proje; C++ ve Python
implementasyonlarının çalışma süresi, bellek kullanımı, ölçeklenebilirlik ve
bellek yönetimi açısından karşılaştırılmasını hedefler.

- **Dil çifti:** C++ ↔ Python
- **Nesne sayıları:** 1.000 – 1.000.000
- **İki mod:** saf O(N²) brute force ve spatial hash (grid) broad phase
- **Ek çıktılar:** ölçüm grafikleri, HTML dashboard, SDL2 canlı animasyon

> **Durum:** C++ tarafı tamamlandı ve ölçüldü. Python tarafı henüz
> implemente edilmedi; aynı CDW1 sahnelerini okuyacak şekilde planlandı.
> Bu README, ödevi değerlendirecek kişinin projeyi sıfırdan derleyip
> çalıştırabilmesi için yazıldı.

---

## İçindekiler

1. [Proje özeti ve gereksinimler](#1-proje-özeti-ve-gereksinimler)
2. [Hızlı başlangıç](#2-hızlı-başlangıç)
3. [Klasör yapısı](#3-klasör-yapısı)
4. [OOP tasarımı](#4-oop-tasarımı)
5. [Algoritmalar](#5-algoritmalar)
6. [Derleme](#6-derleme)
7. [Benchmark kullanımı](#7-benchmark-kullanımı)
8. [Canlı animasyon (SDL2)](#8-canlı-animasyon-sdl2)
9. [Test ve doğrulama](#9-test-ve-doğrulama)
10. [Deney düzeni](#10-deney-düzeni)
11. [Ölçüm sonuçları](#11-ölçüm-sonuçları)
12. [Görseller](#12-görseller)
13. [Literatür karşılaştırması](#13-literatür-karşılaştırması)
14. [Sınırlar ve gelecek çalışmalar](#14-sınırlar-ve-gelecek-çalışmalar)
15. [Kaynaklar](#15-kaynaklar)
16. [Commit geçmişi](#16-commit-geçmişi)

---

## 1. Proje özeti ve gereksinimler

### 1.1 Amaç

Aynı çarpışma tespiti problemini iki dilde ve iki algoritmayla çözmek:

| Eksen | Seçenek A | Seçenek B |
|---|---|---|
| Dil | C++ | Python |
| Algoritma | Brute force (tüm çiftler) | Spatial hash (grid broad phase) |
| Ölçek | 1.000 – 1.000.000 nesne | aynı |
| Metrik | Süre, tepe bellek, aday testi | aynı |

C++ tarafında ayrıca **nesne yönelimli tasarım** (soyut sınıf, kalıtım,
sanal fonksiyon, encapsulation, composition, akıllı işaretçiler) uygulanır.

### 1.2 Gereksinim karşılama tablosu

| Gereksinim | Nerede / nasıl | Durum |
|---|---|---|
| Soyut sınıf | `Shape` (saf sanal `aabb`, `intersects*`) | ✅ |
| Kalıtım | `Circle`, `Rectangle` → `Shape` | ✅ |
| Sanal fonksiyon / polimorfizm | `Shape::intersects` + overload'lar | ✅ |
| Encapsulation | `id_`, `x_`, `y_`, `radius_`, `width_` private/protected | ✅ |
| Composition | `CollisionEngine` → `SpatialHash` | ✅ |
| Bellek yönetimi | `std::unique_ptr<Shape>` | ✅ |
| Brute force | `forEachBruteForce` / `detectBruteForce` | ✅ |
| Spatial hash broad phase | `SpatialHash` + `forEachBroadPhase` | ✅ |
| 1k–1M ölçüm | `measurements/cpp_results.csv` | ✅ (C++) |
| Bellek ölçümü | `VmHWM` / peak RSS, süreç başına | ✅ (C++) |
| C++ ↔ Python kıyası | Aynı CDW1 sahnesi | ⬜ Python sırada |
| Grafikler | `report/figures/*.svg` + `*.png` + dashboard | ✅ |
| Animasyon | SDL2 canlı görüntüleyici | ✅ |
| UML + pseudocode | `report/uml.puml`, `report/pseudocode.md` | ✅ |

### 1.3 Durum tablosu

| Bileşen | Durum |
|---|---|
| C++ çekirdek (`Shape` / `Circle` / `Rectangle` / `AABB`) | ✅ tamam |
| Spatial hash broad phase | ✅ tamam |
| Brute force referans algoritması | ✅ tamam |
| Benchmark + CSV çıktısı | ✅ tamam |
| Birim / doğruluk testleri | ✅ tamam |
| ASan + UBSan doğrulaması | ✅ temiz |
| Hücre boyutu taraması | ✅ tamam |
| Grafikler + HTML dashboard | ✅ tamam |
| SDL2 canlı animasyon | ✅ tamam |
| UML + pseudocode | ✅ tamam |
| Python implementasyonu | ⬜ sırada |
| Nihai rapor / PDF | ⬜ sırada |

---

## 2. Hızlı başlangıç

### 2.1 Gereksinimler

| Araç | Sürüm / not | Zorunlu mu? |
|---|---|---|
| `g++` | C++17 destekli (test: GCC 16.2.1) | ✅ |
| `make` | GNU Make | ✅ |
| `cmake` | ≥ 3.16 (alternatif derleme) | ⬜ |
| `sdl2`, `sdl2_ttf` | Animasyon için (Arch: `pacman -S sdl2 sdl2_ttf`) | ⬜ |
| `python3` | 3.10+ (grafik betiği yalnızca stdlib kullanır) | ⬜ |
| `rsvg-convert` | SVG → PNG | ⬜ |
| ImageMagick (`magick`) | Özet montaj / BMP → PNG | ⬜ |

### 2.2 Üç komutla projeyi gör

```bash
cd OOP

# 1) Derle (SDL2 varsa animasyon dahil)
make -C cpp -j"$(nproc)"

# 2) Animasyonu argümansız çalıştır
make -C cpp run

# 3) Ölçüm grafiklerini üret
python3 report/plot_results.py
```

`make -C cpp run` doğrudan `cpp/build/collision_animate` binary'sini
**hiçbir argüman olmadan** çalıştırır. Varsayılan sahne:

- 400 nesne (%50 daire, %50 dikdörtgen)
- 1600 × 1000 dünya, 64 birimlik hash hücreleri
- spatial hash modu, ızgara açık, 1280 × 800 pencere, 60 FPS hedefi

Argümanlar yalnızca sahneyi özelleştirmek içindir; **zorunlu değildir**.
`make -C cpp run` animasyon penceresi açık kaldığı sürece bekler;
pencereyi `Esc` ile kapatınca 3. adıma geçebilirsiniz.

> **Not:** Animasyon için `sdl2` ve `sdl2_ttf` gerekir. Arch'ta:
> `sudo pacman -S sdl2 sdl2_ttf`. Bu paketler yoksa `make run` yerine
> yalnızca benchmark ve testleri derleyip çalıştırabilirsiniz. Ekransız
> ortamda animasyonu denemek için:
> `./cpp/build/collision_animate --headless --frames 120 --shot /tmp/anim.bmp`

### 2.3 Tek tek denemek için

```bash
# Çekirdek testleri
make -C cpp test

# 10.000 nesne, iki mod, 3 tekrar
./cpp/build/collision_bench --n 10000 --mode both --repeat 3

# 1 milyon nesne, yalnızca spatial hash
./cpp/build/collision_bench --n 1000000 --mode hash --repeat 3

# Brute force ile hash'in aynı çiftleri bulduğunu doğrula
./cpp/build/collision_bench --n 10000 --mode both --verify
```

Örnek çıktı:

```
[hash] n=10000 repeats=3 mean=0.001454s ... collisions=842 candidates=20534 ...
[brute] n=10000 repeats=3 mean=0.310523s ... collisions=842 candidates=49995000 ...
```

---

## 3. Klasör yapısı

```
OOP/
├── README.md                    # bu dosya
├── cpp/
│   ├── include/collision/
│   │   ├── aabb.hpp             # AABB, overlaps()
│   │   ├── shape.hpp            # soyut Shape + setPosition
│   │   ├── circle.hpp           # Circle
│   │   ├── rectangle.hpp        # Rectangle
│   │   ├── spatial_hash.hpp     # hücre haritası, uint64 anahtar
│   │   ├── collision_engine.hpp # brute + broad phase, aday sayacı
│   │   └── world.hpp            # deterministik sahne + CDW1
│   ├── src/                     # .cpp implementasyonları
│   ├── app/
│   │   ├── benchmark.cpp        # ölçüm CLI'ı, CSV, verify, export
│   │   └── animate.cpp          # SDL2 canlı animasyon
│   ├── tests/test_collision.cpp # birim + parite testleri
│   ├── Makefile                 # make / make test / make animate / make run
│   ├── CMakeLists.txt           # alternatif derleme
│   └── run_benchmarks.sh        # N taraması → measurements/cpp_results.csv
├── python/                      # Python implementasyonu (sırada)
├── measurements/
│   ├── cpp_results.csv          # ana benchmark satırları
│   └── cell_sweep.csv           # hücre boyutu taraması
├── data/
│   └── .gitkeep                 # CDW1 sahneleri --export ile buraya üretilir
└── report/
    ├── plot_results.py          # stdlib SVG/PNG/dashboard üretici
    ├── figures/                 # 7 grafik + overview + dashboard + animasyon
    ├── uml.puml                 # PlantUML sınıf diyagramı
    └── pseudocode.md            # brute / hash / narrow phase pseudocode
```

---

## 4. OOP tasarımı

### 4.1 Sınıf diyagramı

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

PlantUML kaynağı: `report/uml.puml`.

### 4.2 Sorumluluklar

| Sınıf | Sorumluluk |
|---|---|
| `Shape` | Ortak kimlik/konum, AABB ve çarpışma arayüzü |
| `Circle` | Yarıçap, daire–daire ve daire–dikdörtgen testleri |
| `Rectangle` | Genişlik/yükseklik, dikdörtgen–dikdörtgen testi |
| `AABB` | Eksen-hizalı kutu, `overlaps()` |
| `SpatialHash` | Hücre boyutu, hücre anahtarı, bucket yönetimi |
| `CollisionEngine` | Şekil sahipliği, brute/hash yürütme, aday sayacı |
| `WorldConfig` | Deterministik sahne parametreleri |
| `animate.cpp` | Hareket katmanı, SDL2 çizimi, HUD, kontroller |

### 4.3 Double dispatch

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

### 4.4 Bellek yönetimi

- Şekiller `std::unique_ptr<Shape>` ile sahiplenilir; kopyalama yoktur.
- `CollisionEngine` yıkıcısı otomatik olarak tüm şekilleri serbest bırakır.
- Hash tablosu `std::unordered_map<uint64_t, std::vector<int>>` kullanır.
- `stamps_` dizisi, aynı adayın birden çok hücrede tekrar test edilmesini
  önler; kare başına ek bellek ayırmaz.
- Animasyon için `Shape::setPosition` eklendi; geniş faz her karede
  yeniden kurulduğu için önbellek geçersizleşmesi sorunu yoktur.

---

## 5. Algoritmalar

### 5.1 Narrow phase

Kenar/köşe teması **çarpışma sayılır** (`<=`).

- **Daire–daire:** `(dx² + dy²) <= (r1 + r2)²`
- **Dikdörtgen–dikdörtgen:** iki eksende AABB örtüşmesi
- **Daire–dikdörtgen:** daire merkezinin dikdörtgene en yakın noktası
  (`std::clamp`) ile merkez arasındaki uzaklık `<= r`

Pseudocode: `report/pseudocode.md`.

### 5.2 Broad phase (spatial hash)

1. Her nesnenin AABB'si, kapsadığı tüm hücrelere `id` olarak yazılır.
2. Her nesne için kendi hücreleri taranır; yalnızca `j > i` olan adaylar
   test edilir (her sırasız çift bir kez).
3. Aynı aday birden çok hücrede görünebildiği için `stamps_` dizisiyle
   tekilleştirilir.

AABB'leri kesişen iki nesne mutlaka en az bir ortak hücreye düştüğünden
yöntem **yanlış negatif üretmez**. Bu özellik, brute force ile hash'in
ürettiği çift kümeleri karşılaştırılarak testlerde doğrulanır.

### 5.3 Karmaşıklık

| | Brute force | Spatial hash |
|---|---|---|
| Zaman | O(N²) | ~O(N + C), C = aday çift sayısı |
| Bellek | O(N) | O(N + dolu hücre sayısı) |
| Aday testi | N(N−1)/2 | yaklaşık komşu çift sayısı |
| Yanlış negatif | yok | yok (AABB kapsaması garantili) |

### 5.4 İki farklı varsayılan: benchmark ve animasyon

Bu iki sahne bilinçli olarak farklı ölçektedir:

| | Benchmark | Animasyon |
|---|---|---|
| Dünya | `10·√N` (N ile büyür) | 1600 × 1000 (sabit) |
| Şekil boyu | 0,5–3 birim | 8–46 birim |
| `cellSize` | 16 | 64 |
| Amaç | Ölçekleme ölçümü | Görsel okunabilirlik + 60 FPS |
| Yoğunluk | N ile yaklaşık sabit | sabit ve düşük |

Benchmark'ta dünya N ile büyütülerek **nesne yoğunluğu sabit** tutulur;
böylece süre artışı yalnızca N'den kaynaklanır. Animasyonda ise sabit
pencereye sığan, gözle takip edilebilir bir sahne tercih edilir.

### 5.5 CDW1 sahne formatı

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

Küçük-endian, IEEE-754 double. `id` = kayıt sırası. Dışa aktarma:

```bash
./cpp/build/collision_bench --n 2000 --mode hash --export ../data/world_2000.bin
```

---

## 6. Derleme

### 6.1 Make ile (önerilen)

```bash
cd OOP/cpp
make -j"$(nproc)"        # bench + tests (+ animate, SDL2 varsa)
make test                # doğruluk testleri
make animate             # yalnızca animasyon binary'si
make run                 # animasyonu argümansız çalıştır
```

`Makefile`, SDL2/SDL2_ttf yoksa animasyon hedefini sessizce atlar; diğer
hedefler yine derlenir. Derleme bayrakları:

```
g++ -O3 -march=native -std=c++17 -Wall -Wextra -Wpedantic
```

### 6.2 CMake ile

```bash
cmake -S OOP/cpp -B OOP/cpp/build-cmake -DCMAKE_BUILD_TYPE=Release
cmake --build OOP/cpp/build-cmake -j
ctest --test-dir OOP/cpp/build-cmake
```

SDL2 bulunamazsa `collision_animate` hedefi atlanır; bunu kapatmak için:

```bash
cmake -S OOP/cpp -B OOP/cpp/build-cmake -DCOLLISION_BUILD_ANIMATION=OFF
```

### 6.3 Sanitizer derlemesi

```bash
cd OOP/cpp
make clean
make CXXFLAGS="-O1 -g -std=c++17 -Wall -Wextra \
  -fsanitize=address,undefined -fno-omit-frame-pointer"
ASAN_OPTIONS=detect_leaks=1 ./build/collision_tests
```

---

## 7. Benchmark kullanımı

### 7.1 Seçenekler

| Seçenek | Açıklama | Varsayılan |
|---|---|---|
| `--n <int>` | Nesne sayısı | 1000 |
| `--mode <mode>` | `brute`, `hash` veya `both` | `both` |
| `--repeat <int>` | Mod başına tekrar | 3 |
| `--seed <uint>` | RNG tohumu | 12345 |
| `--cell <double>` | Hash hücre boyutu | 16 |
| `--world <double>` | Dünya kenarı, `0` = otomatik `10√N` | 0 |
| `--csv <path>` | Sonucu CSV'ye ekle | — |
| `--export <path>` | Sahneyi CDW1 olarak yaz | — |
| `--verify` | Brute ve hash çift kümelerini karşılaştır | kapalı |
| `--quiet` | Yalnızca CSV / verify çıktısı | kapalı |

### 7.2 Örnekler

```bash
# Tek çalıştırma, iki mod
./build/collision_bench --n 10000 --mode both --repeat 3

# 1 milyon nesne, yalnızca hash
./build/collision_bench --n 1000000 --mode hash --repeat 3

# Doğruluk kontrolü
./build/collision_bench --n 10000 --mode both --verify

# Hücre boyutunu değiştir
./build/collision_bench --n 100000 --mode hash --cell 8 --repeat 5

# CSV'ye satır ekle
./build/collision_bench --n 100000 --mode hash --csv ../measurements/cpp_results.csv
```

### 7.3 Tüm N taraması

```bash
cd OOP
REPEAT=5 BRUTE_MAX=10000 ./cpp/run_benchmarks.sh
# → measurements/cpp_results.csv
```

`BRUTE_MAX` üstündeki N'lerde O(N²) çalıştırılmaz; süre O(N²)
ölçeklemesinden ekstrapole edilir. 1M nesnede tek bir brute force turu
yaklaşık 63 dakika sürdüğü için bu bilinçli bir sınırdır. 100.000 nesne ise
tek seferlik olarak gerçekten ölçülmüştür (37,62 s); 500k ve 1M bu ölçülen
noktadan ekstrapole edilir.

### 7.4 CSV şeması

```
n,mode,repeats,mean_sec,min_sec,max_sec,collisions,candidate_tests,peak_rss_kb,rss_kb,cell_size,world_size,seed,compiler
```

- `mean_sec` / `min_sec` / `max_sec`: mod başına tekrar istatistikleri
- `collisions`: bulunan gerçek çarpışma çifti sayısı
- `candidate_tests`: narrow-phase'e giden aday çift sayısı
- `peak_rss_kb`: `VmHWM`, süreç başına tepe bellek
- `rss_kb`: ölçüm anındaki RSS

Her (N, mod) çifti ayrı süreçte çalıştırılır; böylece `VmHWM` o koşuya
aittir.

---

## 8. Canlı animasyon (SDL2)

### 8.1 Argümansız çalıştırma

Animasyon **argüman gerektirmez**. İki eşdeğer yol:

```bash
cd OOP/cpp
make run
# veya
./build/collision_animate
```

Varsayılanlar: 400 nesne, 1600 × 1000 dünya, `cellSize = 64`, spatial hash,
ızgara açık, 1280 × 800 pencere, 60 FPS hedefi.

### 8.2 Ne gösterir?

- Daireler ve dikdörtgenler dünya sınırlarından ve birbirlerinden sekerek
  hareket eder.
- Her karede geniş faz yeniden kurulur; çarpışan nesneler turuncu parlar ve
  birkaç kare sönümlenir.
- HUD'da canlı olarak şunlar görünür:
  - mod (spatial hash / brute force)
  - FPS ve kare süresi
  - çarpışma sayısı
  - narrow-phase aday testi sayısı
  - hücre boyutu ve dünya boyutu
- `H` ile hash ↔ brute force geçişi yapıldığında **aday testi sayısındaki
  fark doğrudan görülür** (aynı sahne, 400 nesne: hash ~674, brute 79.800).

### 8.3 Kontroller

| Tuş | İşlev |
|---|---|
| `Boşluk` | Duraklat / devam et |
| `H` | Spatial hash ↔ brute force |
| `G` | Izgarayı aç / kapat |
| `R` | Sahneyi yeniden üret (yeni tohum) |
| `Esc` | Çık |

### 8.4 Seçenekler

| Seçenek | Açıklama | Varsayılan |
|---|---|---|
| `--n <int>` | Nesne sayısı | 400 |
| `--seed <int>` | Sahne tohumu | 12345 |
| `--cell <double>` | Hash hücre boyutu | 64 |
| `--world <WxH>` | Dünya boyutu | 1600x1000 |
| `--window <WxH>` | Pencere boyutu | 1280x800 |
| `--mode <hash veya brute>` | Başlangıç modu | hash |
| `--fps <int>` | Kare sınırı | 60 |
| `--frames <int>` | N kare sonra çık, `0` = sınırsız | 0 |
| `--shot <path.bmp>` | Son kareyi BMP kaydet | — |
| `--headless` | Pencere açmadan çalış | kapalı |
| `--no-vsync` | VSync kapat | kapalı |
| `--no-grid` | Izgarayı kapat | kapalı |

Örnekler:

```bash
# 1000 nesne, brute force ile başla
./build/collision_animate --n 1000 --mode brute

# Farklı hücre boyutu ve dünya
./build/collision_animate --n 800 --cell 40 --world 2000x1250

# Pencere açmadan 240 kare simüle et ve son kareyi kaydet
./build/collision_animate --n 400 --frames 240 \
    --shot /tmp/anim.bmp --headless

# BMP'yi PNG'ye çevir
magick /tmp/anim.bmp /tmp/anim.png
```

### 8.5 Ekran görüntüleri

Aynı sahne, 400 nesne, 240 kare sonra:

| Spatial hash | Brute force |
|---|---|
| ![Hash](report/figures/animation_hash.png) | ![Brute](report/figures/animation_brute.png) |

HUD'daki `aday` satırı farkı doğrudan gösterir: hash ~674, brute 79.800.

### 8.6 Uygulama notları

- Animasyon, aynı `Shape` / `CollisionEngine` sınıflarını kullanır; ayrı bir
  çarpışma motoru yoktur.
- Fizik basittir: eşit kütleli elastik impuls + hafif konum ayırma. Amaç
  çarpışma tespitini görselleştirmek, tam fizik motoru yazmak değildir.
- Hızlar düşük tutulduğu için sürekli çarpışma tespiti (CCD) gerekmez.
- `--headless` SDL'nin dummy video sürücüsünü kullanır; ekran/GPU olmadan
  kare üretip kaydetmeye yarar.

---

## 9. Test ve doğrulama

### 9.1 Birim testleri

```bash
cd OOP/cpp
make test
```

Kapsam:

- Daire–daire, dikdörtgen–dikdörtgen, daire–dikdörtgen geometri testleri
  (temas, iç içe geçme, ıskalama).
- Spatial hash hücre yerleşimi ve negatif koordinat anahtarları.
- Üç farklı seed ve yoğun bir sahne için **brute force ile hash'in ürettiği
  çift kümelerinin birebir eşitliği**.
- 1.000 / 10.000 / 50.000 nesne × 4 seed ile `--verify`: 12/12 eşleşme.

### 9.2 Bellek güvenliği

```bash
cd OOP/cpp
make clean
make CXXFLAGS="-O1 -g -std=c++17 -Wall -Wextra \
  -fsanitize=address,undefined -fno-omit-frame-pointer"
ASAN_OPTIONS=detect_leaks=1 ./build/collision_tests
```

ASan + UBSan ilk turda gerçek bir tanımsız davranış yakaladı: negatif hücre
koordinatında `int64 << 32`. Anahtar `uint64_t`'ye taşındı ve negatif
koordinat regresyon testi eklendi; güncel durumda sanitizer çıktısı temiz.

### 9.3 CMake + CTest

```bash
cmake -S OOP/cpp -B OOP/cpp/build-cmake -DCMAKE_BUILD_TYPE=Release
cmake --build OOP/cpp/build-cmake -j
ctest --test-dir OOP/cpp/build-cmake --output-on-failure
```

Beklenen: `100% tests passed`.

---

## 10. Deney düzeni

### 10.1 Ortam

| Bileşen | Değer |
|---|---|
| CPU | 12th Gen Intel Core i5-12450H (8C / 12T) |
| RAM | 7,5 GiB |
| OS | Omarchy / Linux 7.2.14 x86_64 |
| Derleyici | g++ (GCC) 16.2.1 |
| Bayraklar | `-O3 -march=native -std=c++17` |
| Tekrar | 5 (ana tablo; 100k brute tek tur) |
| Seed | 12345 |
| `cellSize` | 16 |
| Dünya | `10·√N` |

### 10.2 Sahne üretimi

- Nesnelerin yaklaşık %50'si daire: yarıçap 0,5–2 birim.
- Yaklaşık %50'si dikdörtgen: kenar 0,5–3 birim.
- Konumlar dünya içinde tekdüze dağıtılır.
- `std::mt19937_64` + sabit seed → tekrarlanabilir sahne.
- Aynı sahne CDW1 ile dışa aktarılabilir; Python aynı dosyayı okuyacak.

### 10.3 Ölçülenler

| Metrik | Nasıl |
|---|---|
| Süre | `std::chrono::steady_clock`, tekrar ortalaması |
| Tepe bellek | `/proc/self/status` → `VmHWM`, süreç başına |
| Çarpışma | Bulunan çift sayısı |
| Aday testi | Hash tarafında `lastCandidateTests()`, brute'ta `N(N−1)/2` |
| Doğruluk | `--verify`: brute ve hash çift kümeleri birebir mi? |

### 10.4 Neden brute force 100k'da duruyor?

Brute force O(N²) olduğu için 1M'de tek tur ~63 dakika sürer. Bu nedenle
`run_benchmarks.sh` varsayılan olarak `BRUTE_MAX=10000` üstünde brute
çalıştırmaz; 100k ayrıca tek seferlik ölçülmüş, 500k/1M ise bu noktadan
ekstrapole edilmiştir. Ekstrapolasyonlar tabloda `≈` ile işaretlidir.

---

## 11. Ölçüm sonuçları

### 11.1 Ana tablo (C++)

| N | C++ brute (s) | C++ hash (s) | Hash hızlanması | Aday testi (brute → hash) | Hash tepe RSS |
|---:|---:|---:|---:|---:|---:|
| 1.000 | 0,001562 | 0,000209 | 7,5× | 499.500 → 1.844 (271×) | 4,0 MB |
| 10.000 | 0,310523 | 0,001454 | 213,6× | 49.995.000 → 20.534 (2.435×) | 5,1 MB |
| 100.000 | 37,624 | 0,021950 | 1.714× | 4.999.950.000 → 205.139 (24.373×) | 15,2 MB |
| 500.000 | — (≈941) | 0,205947 | ≈4.567× | 124.999.750.000 → 1.025.563 (121.884×) | 59,8 MB |
| 1.000.000 | — (≈3.762) | 0,498267 | ≈7.551× | 499.999.500.000 → 2.056.595 (243.119×) | 115,7 MB |

100.000 brute force değeri ölçülmüştür (tek tur). 500k–1M değerleri bu
ölçülen noktadan O(N²) ölçeklemesiyle ekstrapoledir. 100k'da ölçülen 37,6 s,
eski ekstrapolasyonun (31,1 s) önbellek etkileri yüzünden iyimser kaldığını
gösteriyor. Ham veriler: `measurements/cpp_results.csv`.

### 11.2 Gözlemler

- Hash modu 1M nesnede ~0,5 s; brute force aynı boyutta ekstrapolasyonla
  ~63 dakika. Hızlanma N ile büyüyor.
- Aday testi azaltma oranı da N ile büyüyor: 1M'de 500 milyar çift yerine
  ~2 milyon narrow-phase testi.
- Hash'in bellek maliyeti N ile doğrusal artıyor (hücre başına `vector`
  ve `unordered_map` yükü). 1M için ~116 MB.
- Brute force bellek açısından hafif (yalnızca şekiller), ama CPU'da
  ölçeklenmiyor.
- Hash'in sabit maliyeti küçük N'de baskın: 1k'da hızlanma yalnızca 7,5×.

### 11.3 Hücre boyutu taraması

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

### 11.4 Python tarafı (planlanan)

Python implementasyonu eklendiğinde aynı `data/*.bin` CDW1 sahneleri
okunacak; böylece iki dil birebir aynı girdiyle karşılaştırılacak. İlk
çalıştırma (import / warm-up) ayrı raporlanacak. Hedef tablo:

| N | C++ brute | C++ hash | Py brute | Py hash | C++ bellek | Py bellek |
|---:|---:|---:|---:|---:|---:|---:|
| 1.000 | 1,56 ms | 0,21 ms | — | — | 4,0 MB | — |
| 10.000 | 310,5 ms | 1,45 ms | — | — | 5,1 MB | — |
| 100.000 | 37,62 s | 21,95 ms | — | — | 15,2 MB | — |
| 500.000 | ≈941 s | 205,95 ms | — | — | 59,8 MB | — |
| 1.000.000 | ≈3.762 s | 498,27 ms | — | — | 115,7 MB | — |

---

## 12. Görseller

Grafikler `python3 report/plot_results.py` ile üretilir. Betik **yalnızca
Python standart kütüphanesini** kullanır; PNG için `rsvg-convert`, özet
montaj için ImageMagick gerekir. Sayı biçimi Türkçedir (binlik nokta,
ondalık virgül).

### 12.1 Süre – N

![Süre](report/figures/fig1_time_vs_n.png)

Brute force O(N²) büyürken spatial hash yaklaşık doğrusal kalıyor.
1M nesnede hash 0,50 s; brute force'un aynı boyutta ~63 dakika sürmesi
bekleniyor.

### 12.2 Hızlanma – N

![Hızlanma](report/figures/fig3_speedup_vs_n.png)

Hızlanma N ile büyüyor: 1k'da 7,5×, 100k'da 1.714×, 1M'de ekstrapolasyonla
~7.551×.

### 12.3 Tepe bellek – N

![Bellek](report/figures/fig2_memory_vs_n.png)

Hash tablosu N ile doğrusal büyüyor; 1M nesnede ~116 MB. Brute force
yalnızca şekilleri tuttuğu için çok daha hafif.

### 12.4 Aday çift sayısı – N

![Adaylar](report/figures/fig4_candidates_vs_n.png)

1M nesnede brute force 500 milyar çift denerken spatial hash ~2,06 milyon
aday üretiyor (243.119× az).

### 12.5 Hücre boyutu etkisi

![Hücre süresi](report/figures/fig5_cell_time.png)

![Hücre belleği](report/figures/fig6_cell_memory.png)

Küçük hücre adayları azaltıyor ama hash tablosu yükünü artırıyor. Bu seyrek
sahnede 16 en iyi denge.

### 12.6 Literatür karşılaştırması

![Literatür](report/figures/fig7_literature.png)

Farklı dil, donanım ve yoğunluklar; mutlak süreler değil oranlar
kıyaslanabilir. Ayrıntılı tablo Bölüm 13'te.

### 12.7 Dashboard

`report/figures/dashboard.html` tüm grafikleri ve öne çıkan metrikleri tek
dosyada toplar. SVG'ler satır içine gömüldüğü için tek başına taşınabilir.

### 12.8 Özet montaj

`report/figures/overview.png` ilk dört grafiğin 2×2 özetidir.

---

## 13. Literatür karşılaştırması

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

- **Shendriks** ile aynı sınıf donanımda (i7-12700H vs i5-12450H) brute
  force süresi %17 içinde: 1,88 ms vs 1,56 ms. Bu, ölçüm düzeneğimizin
  makul olduğunun iyi bir göstergesi. Hash tarafındaki fark sahne
  yoğunluğundan (onların 640×360 dünyasında 32×32 kutular çok daha sık)
  kaynaklanıyor.
- **m2-md** ile hücre/nesne oranı eşitlendiğinde aday azaltma neredeyse
  birebir: 14.323 vs 15.035 aday (20.000 nesne). Bu, broad-phase'in
  "hiçbir gerçek çarpışmayı kaçırmama" özelliğinin bağımsız bir
  doğrulaması.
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

---

## 14. Sınırlar ve gelecek çalışmalar

### 14.1 Bilinen sınırlar

- **Python tarafı henüz yok.** Bu README'deki tüm sayısal sonuçlar C++
  ölçümleridir. CDW1 formatı ve `data/*.bin` altyapısı Python için hazırdır.
- **Brute force 100k üstünde ölçülmedi.** O(N²) maliyeti nedeniyle
  500k/1M değerleri ekstrapolasyondur; tabloda `≈` ile işaretlidir.
- **Animasyon fiziği basitleştirilmiştir.** Eşit kütleli elastik impuls ve
  hafif konum ayırma kullanılır; gerçekçi fizik hedeflenmez.
- **Sürekli çarpışma tespiti (CCD) yok.** Şekiller kare başına birkaç piksel
  hareket ettiği için tünelleme pratikte görülmez.
- **Yalnızca 2B.** 3B genişletme kapsam dışıdır.
- **Statik benchmark.** Ana ölçüm tek bir sahne üzerinde yapılır; dinamik
  sahne ölçümü ayrı bir çalışmadır.

### 14.2 Planlanan adımlar

1. Python implementasyonu (`python/`): aynı sınıf hiyerarşisi, aynı CDW1
   okuyucu, `time.perf_counter` + `tracemalloc` / `psutil` ölçümleri.
2. Aynı N seti ve `cellSize = 16` için Python taraması →
   `measurements/python_results.csv`.
3. Grafiklere Python eğrilerini ekle (süre–N, bellek–N, C++/Python oranı).
4. Quadtree / BVH gibi alternatif broad-phase yapılarıyla karşılaştırma.
5. SIMD / çok iş parçacıklı geniş faz denemeleri.
6. Nihai rapor: UML, pseudocode, ölçüm ortamı, yorumlar ve PDF.

---

## 15. Kaynaklar

### 15.1 Literatür

- S. Hendriks, "Shmup Devlog #3 — Collisions", 2026.
  <https://shendriks.dev/devlog/2d-shmup/0003-collisions>
- Raduacg, "Broadphase Collision (Spatial Hashing)",
  game-mechanics-optimizations.
  <https://github.com/raduacg/game-mechanics-optimizations>
- m2-md, "Shaking Hands with Everyone — Broad-Phase Collision & Spatial
  Hashing".
  <https://github.com/m2-md/broad-phase-collision-spatial-hash>
- CST Solution, "At how many objects does naive collision detection break?",
  2026. <https://cstsolution.com/blog/collision-broadphase>
- J. Bruce, "Broad-Phase Collision Detection with CUDA", CMU thesis, Bölüm 3.
  <https://cs.cmu.edu/~jbruce/thesis/chapters/thesis-ch03.pdf>

### 15.2 Araçlar

- SDL2 / SDL2_ttf — canlı animasyon
- `rsvg-convert` — SVG → PNG
- ImageMagick — montaj, BMP → PNG
- PlantUML — `report/uml.puml`

---

## 16. Commit geçmişi

Bu tablo kod kilometre taşlarını listeler; README ve doküman
güncellemeleri ayrıca commit edilir.

| Commit | İçerik |
|---|---|
| `2692223` | İlk C++ motor: Shape/Circle/Rectangle, spatial hash, benchmark |
| `5e29992` | Negatif koordinat UB düzeltmesi, aday metriği, hücre boyutu 16 |
| `92bf600` | Grafikler, HTML dashboard, 100k brute ölçümü |
| `b6cf9f1` | SDL2 canlı animasyon görüntüleyici |

---

## Özet

- **Doğruluk:** Brute force ve spatial hash, 12/12 seed/N kombinasyonunda
  birebir aynı çift kümelerini üretiyor; ASan/UBSan temiz.
- **Ölçekleme:** 1M nesnede hash ~0,5 s, brute force ekstrapolasyonla
  ~63 dakika; aday testi 500 milyardan ~2 milyona düşüyor.
- **Bellek:** Hash 1M'de ~116 MB; brute force çok daha hafif ama CPU'da
  ölçeklenmiyor.
- **Görselleştirme:** 7 grafik + dashboard + SDL2 canlı animasyon.
- **Sıradaki adım:** Aynı CDW1 sahneleriyle Python implementasyonu ve
  C++ ↔ Python kıyası.
