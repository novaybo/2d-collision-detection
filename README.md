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
| Python implementasyonu | ⬜ sırada |
| Grafikler ve rapor | ⬜ sırada |

## Klasör yapısı

```
OOP/
├── cpp/
│   ├── include/collision/   # aabb, shape, circle, rectangle, spatial_hash,
│   │                        # collision_engine, world
│   ├── src/                 # .cpp implementasyonları
│   ├── app/benchmark.cpp    # ölçüm aracı (CLI)
│   ├── tests/               # doğruluk testleri
│   ├── Makefile
│   ├── CMakeLists.txt
│   └── run_benchmarks.sh    # N taraması → measurements/cpp_results.csv
├── python/                  # Python implementasyonu (sırada)
├── measurements/            # CSV ölçüm çıktıları
├── data/                    # paylaşılan sahne dosyaları (CDW1)
└── report/                  # UML, pseudocode, rapor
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
│ - cells: map<int64,    │◄───────┤ - hash: SpatialHash          │
│          vector<int>>  │  composition                          │
│ + insert(AABB, int)    │        │ + addShape(...)              │
│ + bucket(int64)        │        │ + forEachBruteForce(...)     │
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

- `cellSize = 4.0`
- dünya kenarı `10 * sqrt(N)` → nesne yoğunluğu N ile yaklaşık sabit kalır,
  böylece ölçekleme karşılaştırması dünya boyutundan etkilenmez.

## Derleme

```bash
cd OOP/cpp
make -j"$(nproc)"        # build/collision_bench, build/collision_tests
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

# CSV'ye satır ekle
./build/collision_bench --n 100000 --mode hash --csv ../measurements/cpp_results.csv

# Python ile aynı sahneyi kullanmak için dışa aktar
./build/collision_bench --n 100000 --mode hash --export ../data/world_100000.bin
```

Tüm N taraması:

```bash
cd OOP
REPEAT=3 BRUTE_MAX=10000 ./cpp/run_benchmarks.sh
# → measurements/cpp_results.csv
```

`BRUTE_MAX` üstündeki N'lerde O(N²) çalıştırılmaz; süre O(N²) ölçeklemesinden
ekstrapole edilir. 1M nesnede tek bir brute force turu yaklaşık 50 dakika
sürdüğü için bu bilinçli bir sınırdır.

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

## Ölçüm sonuçları (C++)

Ortam:

- CPU: 12th Gen Intel Core i5-12450H (8 çekirdek / 12 iş parçacığı)
- RAM: 7,5 GiB
- OS: Omarchy / Linux 7.2.14 x86_64
- Derleyici: g++ (GCC) 16.2.1, `-O3 -march=native`
- `cellSize = 4`, dünya = `10*sqrt(N)`, seed = 12345, 3 tekrar ortalaması

| N | C++ brute (s) | C++ hash (s) | Hash hızlanması | Hash tepe RSS |
|---:|---:|---:|---:|---:|
| 1.000 | 0,001668 | 0,000363 | 4,6× | 4,2 MB |
| 10.000 | 0,308809 | 0,003332 | 92,7× | 6,3 MB |
| 100.000 | — (≈30,9) | 0,054324 | ≈569× | 27,9 MB |
| 500.000 | — (≈772) | 0,423341 | ≈1.825× | 123,7 MB |
| 1.000.000 | — (≈3.088) | 0,914482 | ≈3.378× | 243,7 MB |

Parantez içi değerler O(N²) ölçeklemesinden ekstrapoledir; ölçülen değil.
Ham veriler: `measurements/cpp_results.csv`.

Gözlemler:

- Hash modu 1M nesnede ~0,9 s; brute force aynı boyutta teorik olarak
  ~50 dakika. Fark N ile büyüyor.
- Hash'in bellek maliyeti N ile doğrusal artıyor (hücre başına `vector`
  ve `unordered_map` yükü). 1M için ~244 MB.
- Brute force bellek açısından hafif (yalnızca şekiller), ama CPU'da
  ölçeklenmiyor.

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
2. Aynı N seti için Python taraması → `measurements/python_results.csv`.
3. Grafikler: süre–N (log-log, 4 eğri), bellek–N, C++/Python hızlanma oranı.
4. Rapor: UML (PlantUML), pseudocode, ölçüm ortamı ve yorumlar.
5. Excel kaydı: grup üyeleri + dil çifti + proje adı.
