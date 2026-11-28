---
title: "2B Çarpışma Tespiti Motoru: C++ ve Python Karşılaştırması"
subtitle: "MTM 4661 Nesneye Yönelik İleri Programlama — Araştırma Ödevi"
---

# 2B Çarpışma Tespiti Motoru: C++ ve Python Karşılaştırması

| | |
|---|---|
| **Ders** | MTM 4661 Nesneye Yönelik İleri Programlama — Araştırma Ödevi |
| **Dil çifti** | C++17 ↔ Python 3 (CPython) |
| **Kod deposu** | <https://github.com/novaybo/2d-collision-detection> |
| **Teslim** | 16.12.2026 |

| Grup üyesi | Öğrenci no |
|---|---|
| ⟨Ad Soyad 1⟩ | ⟨no⟩ |
| ⟨Ad Soyad 2⟩ | ⟨no⟩ |
| ⟨Ad Soyad 3⟩ | ⟨no⟩ |
| ⟨Ad Soyad 4⟩ | ⟨no⟩ |

---

## Özet

Bu çalışmada 2B uzayda daire ve eksen-hizalı dikdörtgenler arasındaki
çarpışmaları bulan nesne yönelimli bir motor, C++17 ve Python 3'te aynı sınıf
tasarımı ve aynı algoritmalarla yazılmıştır. Motor iki modda çalışır: tüm
çiftleri deneyen O(N²) kaba kuvvet (brute force) ve uzamsal hash (spatial hash)
tabanlı geniş faz (broad phase). İki dil, C++'ın ürettiği ortak ikili sahne
dosyaları üzerinden **birebir aynı girdiyi** işler ve 1.000 – 1.000.000 nesne
aralığındaki her ölçümde **aynı çarpışma ve aday testi sayısını** bulur;
dolayısıyla ölçülen farklar algoritmadan değil dilden kaynaklanır.

Başlıca bulgular: Python (CPython 3.14) spatial hash modunda C++'tan
**12–18×**, brute force modunda **37–77×** yavaştır ve **3,3–4,3×** daha fazla
bellek kullanır. Buna karşın algoritma seçimi dil seçiminden çok daha
belirleyicidir: 100.000 nesnede **Python + spatial hash, C++ + brute force'tan
yaklaşık 100× hızlıdır.** C++'ın derleme bedeli (temiz derleme ≈2,4 s) Python'un
hazırlık maliyetinden (≈0,04 s) büyüktür, ancak tek bir 1M nesnelik turda
kapanır.

---

## 1. Giriş

### 1.1 Uygulama

Çarpışma tespiti; oyun motorları, fizik simülasyonları, robotik yol planlama ve
parçacık sistemlerinin temel yapı taşıdır. Problem basittir — "N nesneden
hangileri birbirine değiyor?" — ancak naif çözüm N(N−1)/2 çift dener ve
1.000.000 nesnede yaklaşık 500 milyar teste ulaşır. Pratik motorlar bu yüzden
iki aşamalı çalışır [1]:

1. **Geniş faz (broad phase):** Ucuz bir uzamsal yapı ile "çarpışıyor olabilir"
   aday çiftleri bulur.
2. **Dar faz (narrow phase):** Yalnızca adaylar için kesin geometrik testi yapar.

Uygulamamız:

- İki şekil türü: **daire** ve **eksen-hizalı dikdörtgen (AABB)**,
- Kesin dar faz testleri: daire–daire, dikdörtgen–dikdörtgen, daire–dikdörtgen,
- Geniş faz olarak **tekdüze ızgara tabanlı spatial hash** [1, 2],
- Karşılaştırma ölçütü olarak **brute force** modu,
- Ölçüm aracı (benchmark), birim testleri ve C++ tarafında SDL2 ile canlı
  animasyon görüntüleyici içerir.

### 1.2 İkinci dil: Python

Python; dinamik tipli, yorumlanan (bytecode'a derlenip sanal makinede
çalıştırılan), çöp toplayıcılı ve "her şey nesnedir" ilkesine dayanan çok
paradigmalı bir dildir. Ölçümlerde referans uygulama olan **CPython 3.14.10**
kullanılmıştır. Python'da sınıf, kalıtım, soyut sınıf (`abc` modülü),
özellik (`@property`) ve dinamik bağlama (dynamic dispatch) dilin doğal
parçasıdır; ancak erişim belirleyiciler (`private`/`protected`) yoktur ve tip
denetimi çalışma zamanında yapılır.

### 1.3 Seçim gerekçeleri

**Uygulama neden çarpışma tespiti?**

- **OOP'ye doğal uyum:** "Şekil" soyut kavramı, ondan türeyen somut şekiller ve
  iki dinamik tipe göre doğru testi seçme ihtiyacı (çift dağıtım, *double
  dispatch*) soyut sınıf, kalıtım ve çok biçimliliği zorunlu olarak kullandırır.
- **Ölçeklenebilirliği doğal olarak sınar:** Nesne sayısı 1.000'den 1.000.000'a
  çıkarılabilir; O(N²) ve ~O(N) iki algoritma aynı kodda karşılaştırılabilir.
- **Bellek yoğun:** Milyonlarca küçük nesne, iki dilin nesne düzeni ve bellek
  yönetimi farkını görünür kılar.
- **Doğrulanabilir:** Brute force kesin referanstır; geniş fazın sonucu onunla
  birebir karşılaştırılabilir.

**İkinci dil neden Python?**

- Derlenen/statik tipli C++ ile yorumlanan/dinamik tipli Python, yürütme
  modeli açısından en zıt iki uçtur; farklar grafiklerde en net bu çiftte
  görülür.
- Python bilimsel hesaplama ve prototiplemede en yaygın dildir; "Python'da
  prototip, C++'ta üretim" ikilemi pratikte sık karşılaşılan bir karardır.
- Grup üyelerinin Python deneyimi, kodun idiomatik yazılmasını sağlamıştır.

### 1.4 Literatür

**Çarpışma tespiti.** Ericson [1], geniş faz yapılarını (tekdüze ızgara,
hiyerarşik ızgara, quadtree, BVH, sweep-and-prune) karşılaştırır ve tekdüze
ızgaranın, nesne boyutlarının benzer olduğu sahnelerde en basit ve en hızlı
seçeneklerden biri olduğunu belirtir. Teschner vd. [2], ızgarayı sonsuz bir
uzaya bir hash fonksiyonu ile eşleyen *optimized spatial hashing* yöntemini
önerir; bizim `SpatialHash` sınıfımız bu fikrin 2B ve tam sayı anahtarlı
basit bir biçimidir.

**Dil karşılaştırmaları.** Prechelt [3], aynı problemi yedi dilde yazdırarak
betik dillerinin C/C++'tan genellikle birkaç kat ile bir mertebe arası yavaş
ama daha kısa sürede ve daha az kodla yazıldığını göstermiştir. Pereira vd.
[4], 27 dili *Computer Language Benchmarks Game* problemleri üzerinde
karşılaştırmış; Python'un C'ye göre ortalama yaklaşık **72× daha yavaş** ve
yaklaşık **2,8× daha fazla bellek** kullandığını raporlamıştır.

**Benzer uygulamalar.** Açık kaynakta spatial hash ile brute force'u karşılaştıran
çalışmalar mevcuttur: C# / .NET [5], GDScript / Godot [6], TypeScript [7] ve
JavaScript / Node.js [8]. Bu çalışmaların hepsi tek dilde iki algoritmayı
karşılaştırır.

**Benzer ve farklı yönlerimiz.**

| | Literatür [5–8] | Dil karşılaştırmaları [3, 4] | Bu çalışma |
|---|---|---|---|
| Algoritma kıyası (brute ↔ hash) | ✅ | — | ✅ |
| Dil kıyası | — | ✅ | ✅ |
| Aynı girdinin iki dilde işlenmesi | — | kısmen | ✅ (ortak ikili sahne) |
| Diller arası iş eşitliğinin doğrulanması | — | — | ✅ (aday sayısı eşit) |
| OOP tasarım kıyası (aynı sınıf hiyerarşisi) | — | — | ✅ |
| 1M nesneye kadar ölçek | kısmen | — | ✅ |

Bulgularımız literatürle tutarlıdır: brute force modundaki Python/C++ oranı
(37–77×) Pereira vd.'nin ~72× ortalamasıyla aynı mertebededir; bellek oranı
(3,3–4,3×) ise onların ~2,8× değerinden biraz yüksektir, çünkü bizim
uygulamamız milyonlarca küçük nesneden oluşur ve nesne başlığı yükü baskındır.
Literatürle ayrıntılı sayısal kıyas için bkz. Bölüm 4.9.

---

## 2. Uygulamanın Algoritması

Bu bölüm dilden bağımsızdır.

### 2.1 Problem tanımı

Girdi: N şekil; her biri bir kimlik (`id`), merkez (`x`, `y`) ve
türüne göre yarıçap ya da genişlik/yükseklik taşır.
Çıktı: Kesişen tüm sırasız `(i, j)` çiftleri, `i < j`. Kenar veya köşe teması
çarpışma sayılır (`≤`).

### 2.2 Dar faz testleri

| Çift | Test |
|---|---|
| Daire–daire | Merkezler arası uzaklığın karesi ≤ (r₁ + r₂)² — karekök gerekmez |
| Dikdörtgen–dikdörtgen | İki eksende de aralıklar örtüşüyor mu (AABB testi) |
| Daire–dikdörtgen | Daire merkezinin dikdörtgene en yakın noktası `clamp` ile bulunur; bu noktaya uzaklığın karesi ≤ r² |

### 2.3 Brute force

Her sırasız çift tam bir kez denenir: N(N−1)/2 dar faz testi, **O(N²)** zaman,
O(1) ek bellek.

### 2.4 Spatial hash geniş fazı

Düzlem `cellSize` kenarlı karelere bölünür. Hücre koordinatı
`(⌊x / cellSize⌋, ⌊y / cellSize⌋)` iki 32 bitlik tam sayı olarak tek bir 64 bitlik
anahtara paketlenir ve bir hash tablosunda yalnızca **dolu** hücreler tutulur
(sonsuz düzlem, sabit bellek ızgarası gerekmez).

1. **Yerleştirme:** Her şeklin sınır kutusu (AABB) kapsadığı tüm hücrelere
   şeklin indeksiyle yazılır.
2. **Sorgu:** Her şekil `i` için kendi hücrelerindeki şekiller taranır; yalnızca
   `j > i` olanlar alınır (her çift bir kez).
3. **Tekilleştirme:** Bir aday birden çok ortak hücrede görünebilir. Her `i` için
   artan bir "damga" (stamp) değeri kullanılır; `stamps[j] == damga` ise `j`
   bu tur zaten denenmiştir. Bu yöntem her tur için küme oluşturmaz, O(1)'dir.
4. **Dar faz:** Kalan adaylar için kesin test yapılır.

**Doğruluk:** AABB'leri kesişen iki şekil mutlaka en az bir ortak hücreye
düşer; bu nedenle yöntem **yanlış negatif üretmez**. Bu özellik testlerde
brute force sonucu ile karşılaştırılarak doğrulanır.

### 2.5 Karmaşıklık

| | Brute force | Spatial hash |
|---|---|---|
| Zaman | O(N²) | O(N + C), C = aday çift sayısı |
| Ek bellek | O(1) | O(N + dolu hücre sayısı) |
| Dar faz testi | N(N−1)/2 | ≈ komşu çift sayısı |

Nesne yoğunluğu sabitken C, N ile doğrusal büyür; dolayısıyla hash yöntemi
pratikte **~O(N)** davranır.

### 2.6 Sözde kod

```
function BRUTE_FORCE(shapes):
    count ← 0
    for i ← 0 to n−1:
        for j ← i+1 to n−1:
            if shapes[i].intersects(shapes[j]):
                count ← count + 1
    return count

function BROAD_PHASE(shapes, cellSize):
    grid ← empty hash map  (key → list of indices)
    for i ← 0 to n−1:
        for each cell (cx, cy) covered by shapes[i].aabb():
            grid[key(cx, cy)].append(i)

    stamps ← array of n zeros;  stamp ← 0;  count ← 0
    for i ← 0 to n−1:
        stamp ← stamp + 1
        for each cell (cx, cy) covered by shapes[i].aabb():
            for j in grid[key(cx, cy)]:
                if j ≤ i or stamps[j] = stamp: continue
                stamps[j] ← stamp
                if shapes[i].intersects(shapes[j]):     ← dar faz
                    count ← count + 1
    return count

key(cx, cy) = (uint32(cx) << 32) | uint32(cy)

Circle.intersects(other)    = other.intersectsCircle(this)      ← double dispatch
Rectangle.intersects(other) = other.intersectsRectangle(this)
```

### 2.7 UML sınıf diyagramı

İki dilde de aynı sınıf hiyerarşisi kullanılmıştır (PlantUML kaynağı:
`report/uml.puml`).

```
                ┌───────────────────────────────────┐
                │        «abstract» Shape           │
                ├───────────────────────────────────┤
                │ # id: int                         │
                │ # x, y: double                    │
                ├───────────────────────────────────┤
                │ + aabb(): AABB              {abs} │
                │ + intersects(Shape): bool   {abs} │
                │ + intersectsCircle(Circle)  {abs} │
                │ + intersectsRectangle(Rect) {abs} │
                └─────────────────┬─────────────────┘
                                  △
                 ┌────────────────┴────────────────┐
        ┌────────┴─────────┐              ┌────────┴─────────┐
        │      Circle      │              │    Rectangle     │
        ├──────────────────┤              ├──────────────────┤
        │ - radius: double │              │ - width, height  │
        └──────────────────┘              └──────────────────┘

  ┌──────────────────────────────┐ 1   1 ┌──────────────────────────────┐
  │       CollisionEngine        │◆──────│         SpatialHash          │
  ├──────────────────────────────┤       ├──────────────────────────────┤
  │ - shapes: list<Shape>  (1..*)│       │ - cellSize: double           │
  │ - stamps: list<int>          │       │ - cells: map<uint64,list<int>>│
  ├──────────────────────────────┤       ├──────────────────────────────┤
  │ + addShape(Shape)            │       │ + insert(AABB, id)           │
  │ + forEachBruteForce(onPair)  │       │ + cellX(x), cellY(y)         │
  │ + forEachBroadPhase(onPair)  │       │ + keyFor(cx, cy) {static}    │
  │ + lastCandidateTests()       │       │ + bucket(key)                │
  └──────────────────────────────┘       └──────────────────────────────┘
       ◆ composition: motor, hash tablosunun ve şekillerin tek sahibidir
```

### 2.8 Ölçüm akışı

```
 C++ collision_bench --export        ┌─────────────────────┐
 (mt19937_64, seed=12345) ──────────▶│ data/world_N.bin    │ (CDW1 ikili sahne)
                                     └──────┬───────┬──────┘
                                            │       │
                         C++ benchmark ◀────┘       └────▶ Python benchmark.py
                         (sahneyi aynı seed ile          (dosyayı okur)
                          yeniden üretir)
                                │                                │
                   brute / hash × tekrar                brute / hash × tekrar
                                │                                │
                  cpp_results.csv                      python_results.csv
                                └───────────┬────────────────────┘
                                            ▼
                           report/plot_results.py → grafikler
```

---

## 3. Uygulamanın Programlama Dillerine Göre Tasarımı

### 3.1 Genel eşleme

| Kavram | C++ | Python |
|---|---|---|
| Soyut sınıf | Saf sanal fonksiyon (`= 0`) | `abc.ABC` + `@abstractmethod` |
| Kalıtım | `class Circle final : public Shape` | `class Circle(Shape)` |
| Çok biçimlilik | `virtual` → vtable üzerinden çağrı | Her metot dinamik; çalışma zamanında öznitelik araması |
| Double dispatch | `other.intersectsCircle(*this)` | `other.intersects_circle(self)` |
| Kapsülleme | `private` / `protected`, `const` erişimciler | `_ad` adlandırma kuralı + salt-okunur `@property` |
| Kompozisyon | `SpatialHash hash_;` (değer olarak üye) | `self._hash = SpatialHash(...)` (referans) |
| Şekil sahipliği | `std::vector<std::unique_ptr<Shape>>` | `list[Shape]`; referans sayımı + çöp toplayıcı |
| Tip denetimi | Derleme zamanı | Çalışma zamanı (tip ipuçları yalnızca belgeleme) |
| Bellek düzeni | Alanlar bitişik, `double` = 8 byte | Her alan ayrı bir nesneye işaretçi; `__slots__` ile `__dict__` yok |
| Hash tablosu | `std::unordered_map<uint64_t, std::vector<int>>` | `dict[int, list[int]]` |
| Geri çağırma (callback) | Şablon (`template <typename OnPair>`), satır içine alınır | Çağrılabilir nesne, her çağrıda fonksiyon çerçevesi |
| Derleme | `g++ -O3 -march=native`, Make / CMake | Yok; ilk importta otomatik `.pyc` |
| Çekirdek kod (boş/yorum hariç) | 444 satır (`.hpp` + `.cpp`) | 365 satır |

### 3.2 Soyut sınıf

**C++** — `= 0` ile işaretlenen saf sanal fonksiyonlar sınıfı soyut yapar;
`Shape` örneklenmeye çalışılırsa kod **derlenmez**.

```cpp
class Shape {
public:
    Shape(int id, double x, double y) noexcept : id_(id), x_(x), y_(y) {}
    virtual ~Shape() = default;              // türetilmiş yıkıcılar doğru çağrılsın

    virtual AABB aabb() const = 0;
    virtual bool intersects(const Shape& other) const = 0;
    virtual bool intersectsCircle(const Circle& other) const = 0;
    virtual bool intersectsRectangle(const Rectangle& other) const = 0;

protected:
    int id_;
    double x_;
    double y_;
};
```

**Python** — `ABC`'den türeyip `@abstractmethod` kullanan sınıf, soyut
metotların hepsi gerçeklenmeden örneklenirse **çalışma zamanında** `TypeError`
fırlatır.

```python
class Shape(ABC):
    __slots__ = ("_id", "_x", "_y")

    def __init__(self, shape_id: int, x: float, y: float) -> None:
        self._id = shape_id
        self._x = x
        self._y = y

    @abstractmethod
    def aabb(self) -> AABB: ...
    @abstractmethod
    def intersects(self, other: Shape) -> bool: ...
    @abstractmethod
    def intersects_circle(self, other: Circle) -> bool: ...
    @abstractmethod
    def intersects_rectangle(self, other: Rectangle) -> bool: ...
```

**Analiz.** Kavramsal olarak aynı tasarım iki dilde de ifade edilebilmektedir.
Fark, hatanın **ne zaman** yakalandığındadır: C++ derleyicisi eksik bir
gerçeklemeyi ya da yanlış imzayı (`override` anahtar sözcüğü sayesinde)
derleme anında reddeder; Python bunu ancak nesne oluşturulurken fark eder ve
yanlış yazılmış bir metot adını hiç fark etmeyebilir. C++'ta sanal yıkıcı
(`virtual ~Shape()`) unutulursa `unique_ptr<Shape>` üzerinden silme tanımsız
davranıştır; Python'da böyle bir kavram yoktur.

### 3.3 Çift dağıtım (double dispatch)

Bir `Shape&` ile başka bir `Shape&`'in kesişip kesişmediğini bulmak, **iki**
dinamik tipe birden bağlıdır. Ziyaretçi (Visitor) desenine gitmeden, her sınıf
`intersects` içinde kendi tipini **diğer** nesneye bildirir:

```cpp
// C++ — src/circle.cpp
bool Circle::intersects(const Shape& other) const {
    return other.intersectsCircle(*this);      // 2. sanal çağrı: other'ın tipi
}
bool Circle::intersectsCircle(const Circle& other) const {
    const double dx = x_ - other.x_;
    const double dy = y_ - other.y_;
    const double reach = radius_ + other.radius_;
    return dx * dx + dy * dy <= reach * reach;
}
```

```python
# Python — collision/circle.py
def intersects(self, other: Shape) -> bool:
    return other.intersects_circle(self)

def intersects_circle(self, other: Circle) -> bool:
    dx = self._x - other._x
    dy = self._y - other._y
    reach = self._radius + other._radius
    return dx * dx + dy * dy <= reach * reach
```

**Analiz.** Kod satır satır aynıdır. C++'ta her çağrı bir vtable dolaylaması
(birkaç nanosaniye) ve `final` sınıflarda derleyici tarafından devirtualize
edilebilir bir çağrıdır. Python'da ise her `other.intersects_circle(...)`
çağrısı: (1) nesnenin tipinde öznitelik araması, (2) bağlı metot oluşturma,
(3) yeni bir yığın çerçevesi, (4) her aritmetik işlem için kutulanmış `float`
nesneleri demektir. Brute force'ta iç döngünün **tamamı** bu çağrılardan
oluştuğu için dil farkı en çok bu modda büyür (Bölüm 4.6). Python'da aşırı
yükleme (overloading) olmadığından metot adlarının tipe göre farklı olması
(`intersects_circle` / `intersects_rectangle`) zorunludur; C++'ta aynı ad
farklı parametre tipleriyle kullanılabilirdi.

### 3.4 Kapsülleme

```cpp
class Circle final : public Shape {
public:
    double radius() const noexcept { return radius_; }   // yalnızca okuma
private:
    double radius_;
};
```

```python
class Circle(Shape):
    __slots__ = ("_radius",)

    @property
    def radius(self) -> float:          # yalnızca okuma; setter tanımlanmadı
        return self._radius
```

**Analiz.** C++'ta `private` derleyici tarafından **zorlanır**. Python'da `_`
öneki yalnızca bir **sözleşmedir**; `circle._radius = -1` yazılabilir.
Python'da `@property` ile dışarıya salt-okunur arayüz sunulur, ancak sıcak
döngüde (`intersects_circle`) performans için doğrudan `other._radius`
alanına erişilmiştir — aynı sınıf ailesi içinde kabul gören bir Python
pratiğidir; C++'ta ise `Circle` başka bir `Circle`'ın `private` alanına zaten
yasal olarak erişebilir.

### 3.5 Bellek yönetimi ve sahiplik

```cpp
class CollisionEngine {
    std::vector<std::unique_ptr<Shape>> shapes_;   // tek sahip
    SpatialHash hash_;                              // değer olarak gömülü (composition)
    std::vector<int> stamps_;
public:
    template <typename T, typename... Args>
    T& emplaceShape(Args&&... args) {
        auto shape = std::make_unique<T>(std::forward<Args>(args)...);
        T& ref = *shape;
        shapes_.push_back(std::move(shape));        // sahiplik devri, kopya yok
        return ref;
    }
};   // ~CollisionEngine() → tüm şekiller deterministik olarak serbest kalır
```

```python
class CollisionEngine:
    __slots__ = ("_shapes", "_hash", "_stamps", "_stamp_counter", "_last_candidate_tests")

    def __init__(self, cell_size: float = 16.0) -> None:
        self._shapes: list[Shape] = []          # referanslar; nesneler yığında
        self._hash = SpatialHash(cell_size)     # composition (referans ile)
        self._stamps: list[int] = []
```

**Analiz.**

- **C++ (RAII):** Şekillerin ömrü `unique_ptr`'a bağlıdır; kopyalanamaz,
  yalnızca taşınabilir (`std::move`). Motor yok edildiğinde bellek belirli bir
  anda, ek maliyetsiz geri verilir. Hatalı kullanım (çift silme, sarkan işaretçi)
  derleyici tarafından büyük ölçüde engellenir; kalan riskler AddressSanitizer
  ile denetlenmiş, gerçekten de bir tanımsız davranış (negatif hücre
  koordinatında `int64 << 32`) bu yolla bulunup düzeltilmiştir.
- **Python (referans sayımı + döngüsel çöp toplayıcı):** Geliştirici bellekle
  hiç uğraşmaz; sızıntı ve sarkan işaretçi mümkün değildir. Bedeli, **her**
  nesnenin bir başlık (referans sayacı + tip işaretçisi) taşıması ve her
  `float`/`int` değerin de ayrı bir nesne olmasıdır.
- **`__slots__`:** Python nesneleri normalde öznitelikleri bir sözlükte
  (`__dict__`) tutar. `__slots__` bunu sabit bir diziye çevirir. Ölçümümüzde
  (200.000 `Circle`) nesne başına 216 → 176 byte (**−%19**) tasarruf
  sağlamıştır. Python'da geliştiricinin bellek düzenine müdahale edebildiği
  birkaç noktadan biridir.
- **Geçici nesneler:** C++'ta `aabb()` dört `double`'lık bir değeri yığıtta
  (stack) döndürür — maliyeti sıfıra yakındır. Python'da her `aabb()` çağrısı
  yeni bir yığın (heap) nesnesi oluşturur ve hemen çöpe gider.

### 3.6 Spatial hash veri yapısı

```cpp
std::uint64_t SpatialHash::keyFor(int cx, int cy) noexcept {
    const std::uint64_t high = static_cast<std::uint32_t>(cx);
    const std::uint64_t low  = static_cast<std::uint32_t>(cy);
    return (high << 32) | low;
}
void SpatialHash::insert(const AABB& box, int id) {
    for (int cx = cellX(box.minX); cx <= cellX(box.maxX); ++cx)
        for (int cy = cellY(box.minY); cy <= cellY(box.maxY); ++cy)
            cells_[keyFor(cx, cy)].push_back(id);    // yoksa boş vector oluşturulur
}
```

```python
_MASK32 = 0xFFFFFFFF

@staticmethod
def key_for(cx: int, cy: int) -> int:
    return ((cx & _MASK32) << 32) | (cy & _MASK32)

def insert(self, box: AABB, shape_id: int) -> None:
    for cx in range(self.cell_x(box.min_x), self.cell_x(box.max_x) + 1):
        for cy in range(self.cell_y(box.min_y), self.cell_y(box.max_y) + 1):
            key = self.key_for(cx, cy)
            bucket = self._cells.get(key)
            if bucket is None:
                self._cells[key] = [shape_id]
            else:
                bucket.append(shape_id)
```

**Analiz.** Python'da tam sayılar sınırsızdır; C++'taki `static_cast<uint32_t>`
davranışı `& 0xFFFFFFFF` maskesiyle taklit edilmiştir. Testlerde iki dilin
negatif koordinatlar için **bit düzeyinde aynı** anahtarı ürettiği
doğrulanmıştır. C++'ta `operator[]` olmayan anahtarı otomatik oluşturur;
Python'da `dict.get` + koşul (veya `defaultdict`) gerekir. Python'un `dict`
yapısı C ile yazılmış, oldukça optimize bir hash tablosudur; bu yüzden hash
modunda dil farkı brute force'a göre daha küçüktür.

### 3.7 Geniş faz döngüsü ve geri çağırma

C++'ta `forEachBroadPhase` bir **şablondur**: geri çağırma lambda'sı derleme
anında satır içine alınır ve boş lambda için hiç kod üretilmez. Python'da her
çarpışma için gerçek bir fonksiyon çağrısı yapılır. Ayrıca C++'ta
`stampCounter_` 32 bit `int` olduğu için taşma durumunda dizinin sıfırlanması
gerekir; Python'da `int` taşmadığı için bu kontrol gereksizdir — dil
özelliğinin kodu doğrudan sadeleştirdiği bir örnek.

### 3.8 Benzerlik ve farkların özeti

- **Benzerlikler:** Sınıf hiyerarşisi, metot imzaları, algoritma adımları ve
  hatta değişken adları birebir aynı tutulabilmiştir. Python sürümü C++'tan
  satır satır çevrilmiştir; tasarım açısından iki dil de bu problem için
  yeterince ifade gücüne sahiptir.
- **C++'ın sağladıkları:** Derleme anı tip ve imza denetimi, zorlanan
  kapsülleme, değer semantiği (yığıtta `AABB`), sıfır maliyetli soyutlamalar
  (şablon, `final`, satır içi), deterministik bellek yönetimi.
- **Python'un sağladıkları:** Derleme adımı ve yapı sistemi gerektirmemesi,
  daha kısa kod (çekirdek 365 vs 444 satır; başlık/kaynak ayrımı yok), bellek
  hatalarının imkânsız olması, standart kütüphane ile (`struct`, `tracemalloc`,
  `unittest`, `argparse`) ek bağımlılık olmadan ölçüm ve test.

---

## 4. Uygulamanın Ölçüm Deneyi

### 4.1 Deney ortamı

| Bileşen | Değer |
|---|---|
| İşlemci | Intel Core i5-12450H (12. nesil, 4P + 4E çekirdek, 12 iş parçacığı) |
| Bellek | 7,5 GiB |
| İşletim sistemi | Arch Linux tabanlı Omarchy, Linux çekirdeği 7.2.14, x86_64 |
| C++ derleyici | GCC (g++) 16.2.1, `-O3 -march=native -std=c++17` |
| Python yorumlayıcı | CPython 3.14.10 (JIT kapalı, varsayılan derleme) |
| Python kütüphaneleri | Yalnızca standart kütüphane (`struct`, `tracemalloc`, `resource`, `time`) |
| Güç | Prize bağlı; ölçümler sırasında başka yoğun iş çalıştırılmadı |

### 4.2 Sahne ve parametreler

- **Nesne sayıları:** N ∈ {1.000; 10.000; 100.000; 500.000; 1.000.000}.
- **Dağılım:** %50 daire (yarıçap 0,5–2), %50 dikdörtgen (kenar 0,5–3),
  konumlar dünyada tekdüze dağılımlı.
- **Dünya boyutu:** 10·√N kenarlı kare. Böylece **nesne yoğunluğu sabit**
  kalır ve süre artışı yalnızca N'den kaynaklanır.
- **Hücre boyutu:** 16 birim (C++'ta yapılan tarama ile seçilmiştir, bkz. Ek B).
- **Rastgelelik:** `std::mt19937_64`, seed = 12345. C++'ın dağılım fonksiyonu
  Python'da bit düzeyinde aynı üretilemediği için sahne C++ tarafından ikili
  dosyaya (CDW1 formatı) yazılır ve **Python aynı dosyayı okur**.

### 4.3 Ölçüm yöntemi

| Metrik | Yöntem |
|---|---|
| Çalışma süresi | C++: `std::chrono::steady_clock`; Python: `time.perf_counter`. Yalnızca çarpışma tespiti ölçülür (sahne oluşturma hariç). |
| Tekrar | Spatial hash: **5** tekrar; brute force: C++ 1k/10k **5**, diğer tüm brute ölçümleri (100k dahil) **3** tekrar. Tablolarda **ortalama** verilir. |
| Bellek | `/proc/self/status → VmHWM` (sürecin tepe fiziksel belleği), iki dilde aynı kaynak. Her (dil, N, mod) **ayrı süreçte** çalıştırılır. |
| Python yığını | `tracemalloc` ile ayrı bir turda (izleme yavaşlattığı için süre ölçümünden ayrı). |
| İşlemci kullanımı | `getrusage(RUSAGE_SELF)`: kullanıcı + sistem CPU süresi / duvar süresi. |
| Derleme süresi | Temiz ve artımlı derleme, 3 tekrar, tek iş parçacığı (`make -j1`). |
| Brute force sınırı | 500k ve 1M için tek tur C++'ta ~1 saat, Python'da ~1,5 gün sürdüğünden ölçülmemiş, en büyük ölçülen noktadan (100k) O(N²) ile **ekstrapole** edilmiştir (`≈` ile işaretli). |

### 4.4 Doğruluk ve diller arası eşitlik

Karşılaştırmanın geçerli olması için iki dilin **aynı işi** yapması gerekir.
Her N için iki dilin bulduğu çarpışma sayısı ve dar faza giden aday çift sayısı:

| N | Çarpışma (C++ = Python) | Aday testi (C++ = Python) |
|---:|---:|---:|
| 1.000 | 78 | 1.844 |
| 10.000 | 842 | 20.534 |
| 100.000 | 8.458 | 205.139 |
| 500.000 | 42.106 | 1.025.563 |
| 1.000.000 | 84.391 | 2.056.595 |

Sayılar **birebir aynıdır.** Ayrıca her iki dilde de birim testleri brute
force ile spatial hash'in ürettiği çift kümelerinin aynı olduğunu doğrular
(C++: 1k/10k/50k × 4 seed; Python: seyrek ve yoğun rastgele sahneler + C++'ın
dışa aktardığı sahne). Dolayısıyla aşağıdaki süre farkları algoritmadan değil,
**dilden ve yürütme modelinden** kaynaklanır.

### 4.5 Çalışma süresi

<!-- TABLO:SURE -->
| N | C++ brute | C++ hash | Python brute | Python hash |
|---:|---:|---:|---:|---:|
| 1.000 | 1,69 ms | 0,16 ms | 130,3 ms | 2,35 ms |
| 10.000 | 295,9 ms | 1,45 ms | 12,75 s | 25,3 ms |
| 100.000 | 35,09 s | 19,3 ms | 21,4 dk | 346,3 ms |
| 500.000 | ≈14,6 dk | 169,4 ms | ≈8,9 sa | 2,29 s |
| 1.000.000 | ≈58,5 dk | 412,3 ms | ≈35,7 sa | 4,93 s |

Tekrar sayısı: hash 5, brute force 3/5; `≈` = 100k ölçümünden O(N²) ekstrapolasyon.
<!-- /TABLO:SURE -->

![Şekil 1 — Çalışma süresi, iki dil × iki mod (log-log)](figures/fig8_lang_time.png)

**Yorum.**

- Log-log grafikte iki dilin eğrileri **paraleldir**: brute force'un eğimi 2
  (O(N²)), spatial hash'in eğimi ≈1'dir (≈O(N)). Dil, karmaşıklık sınıfını
  değiştirmez; eğriyi yalnızca dikey olarak kaydırır.
- **Algoritma, dilden daha belirleyicidir.** 10k nesnede Python + hash
  (25 ms), C++ + brute force'tan (296 ms) 12×; 100k'da 101× hızlıdır.
  1M nesnede Python + hash 4,9 s'de biterken C++ + brute force ≈58 dakika sürer.
- Python'da brute force 100k nesnede bile 21 dakikadır; Python'da yanlış
  algoritmanın bedeli, C++'takinden çok daha erken hissedilir.

### 4.6 Dil farkının N ile değişimi

<!-- TABLO:ORAN -->
| N | Python / C++ (brute) | Python / C++ (hash) |
|---:|---:|---:|
| 1.000 | 77,2× | 14,6× |
| 10.000 | 43,1× | 17,5× |
| 100.000 | 36,6× | 17,9× |
| 500.000 | — | 13,5× |
| 1.000.000 | — | 11,9× |
<!-- /TABLO:ORAN -->

![Şekil 2 — Python/C++ süre oranı](figures/fig10_lang_ratio.png)

**Farkın nedenleri.**

1. **Brute force'ta fark en büyük:** İç döngü yalnızca "sanal çağrı + birkaç
   kayan nokta işlemi"dir. C++'ta bu, derleyicinin kayıtçılarda tuttuğu birkaç
   makine komutudur. CPython'da ise her adım bir bytecode komutudur; her
   çağrıda öznitelik araması, çerçeve oluşturma ve her ara sonuç için yeni bir
   `float` nesnesi gerekir. Yorumlayıcının sabit maliyeti tamamen açıkta kalır.
2. **Hash modunda fark daha küçük:** Zamanın önemli kısmı hash tablosu
   işlemlerine gider. Python'un `dict` ve `list` yapıları C ile yazılmıştır;
   bu işlemlerde Python "C hızında" çalışır. C++ tarafında ise
   `unordered_map`'in düğüm tabanlı yapısı önbellek kaçırmalarına yol açar.
3. **Oran büyük N'de daralıyor:** 1k brute'ta tüm veri C++ için L1/L2
   önbelleğe sığar ve C++ en avantajlı konumdadır (77×). N büyüdükçe C++ da
   bellek gecikmesine takılır (dağınık `unique_ptr` nesneleri, büyük hash
   tablosu). Python zaten her erişimde işaretçi takip ettiği için görece
   daha az kaybeder; oran hash modunda 18× → 12×'e iner.

### 4.7 Bellek kullanımı

<!-- TABLO:BELLEK -->
| N | C++ hash | Python hash | Python / C++ | Python yığını: şekiller | Python yığını: tur tepe |
|---:|---:|---:|---:|---:|---:|
| 1.000 | 4,1 MB | 17,6 MB | 4,3× | 0,2 MB | 0,3 MB |
| 10.000 | 5,1 MB | 20,7 MB | 4,1× | 1,8 MB | 3,0 MB |
| 100.000 | 15,2 MB | 52,5 MB | 3,5× | 18,3 MB | 29,9 MB |
| 500.000 | 59,8 MB | 201,6 MB | 3,4× | 91,5 MB | 155,2 MB |
| 1.000.000 | 115,8 MB | 386,7 MB | 3,3× | 183,1 MB | 310,5 MB |

Brute force modunda tepe bellek: 1.000: C++ 4,0 MB, Python 17,5 MB; 10.000: C++ 4,6 MB, Python 19,5 MB; 100.000: C++ 10,8 MB, Python 42,2 MB.
<!-- /TABLO:BELLEK -->

![Şekil 3 — Tepe bellek (hash modu)](figures/fig9_lang_memory.png)

**Yorum.**

- **Küçük N'de** fark çoğunlukla yorumlayıcının sabit maliyetidir: boş bir
  CPython süreci ≈9,4 MB, `collision` paketi import edildikten sonra
  ≈12,4 MB kullanır; C++ süreci ≈4 MB.
- **Büyük N'de** nesne başına maliyet belirleyicidir. 1M şekil Python'da
  ≈183 MB (şekil başına ≈190 byte: nesne başlığı + kutulanmış `float`'lar +
  liste girdisi); C++'ta `Circle` 40, `Rectangle` 48 byte + 8 byte
  `unique_ptr` + ayırıcı yükü.
- Python'da hash turu sırasında yığın, şekillerin ≈1,7 katına çıkar
  (183 → 310 MB): hücre listeleri, `dict` girdileri ve geçici `AABB`
  nesneleri.
- Brute force ek veri yapısı kullanmadığı için iki dilde de hafiftir
  (100k: C++ 10,8 MB, Python 42,2 MB).

### 4.8 Ölçeklenebilirlik

<!-- TABLO:OLCEK -->
| N | Hash hızlanması (C++) | Hash hızlanması (Python) |
|---:|---:|---:|
| 1.000 | 10,5× | 55,4× |
| 10.000 | 204× | 504× |
| 100.000 | 1.817× | 3.712× |
| 1.000.000 | ≈8.510× | ≈26.087× |
<!-- /TABLO:OLCEK -->

- Doğru veri yapısının kazancı **Python'da daha büyüktür.** Python'da her dar faz
  testi pahalı olduğundan, testlerin sayısını 500 milyardan 2 milyona indirmek
  daha çok kazandırır.
- N 1.000 kat arttığında (1k → 1M) hash süresi C++'ta ≈2.560×, Python'da
  ≈2.090× artmıştır. Bu, ideal doğrusal artıştan (1.000×) fazladır; nedeni
  hash tablosunun büyüyüp önbelleğe sığmamasıdır (bkz. Ek B, hücre taraması).
- Bellek iki dilde de N ile doğrusal büyür; eğim Python'da ≈3,3 kat diktir.
- **Pratik sınır:** 7,5 GiB RAM'li test makinesinde C++ 1M nesneyi 116 MB ile
  işlerken Python 387 MB kullanmıştır. Aynı bellek bütçesiyle C++ yaklaşık
  3 kat daha büyük sahneleri işleyebilir.

### 4.9 İşlemci kullanımı

<!-- TABLO:CPU -->
| N | Mod | C++ kullanıcı / sistem CPU | C++ CPU % | Python kullanıcı / sistem CPU | Python CPU % |
|---:|---|---:|---:|---:|---:|
| 1.000 | hash | 0,80 ms / 0,00 ms | %99,8 | 11,7 ms / 0,09 ms | %99,9 |
| 10.000 | hash | 7,20 ms / 0,02 ms | %99,7 | 126,1 ms / 0,00 ms | %99,8 |
| 100.000 | hash | 96,2 ms / 0,09 ms | %99,7 | 1,72 s / 6,02 ms | %99,8 |
| 500.000 | hash | 842,7 ms / 0,00 ms | %99,5 | 11,39 s / 14,0 ms | %99,8 |
| 1.000.000 | hash | 2,05 s / 7,07 ms | %99,7 | 24,51 s / 68,7 ms | %99,8 |
| 1.000 | brute | 8,40 ms / 0,00 ms | %99,6 | 390,5 ms / 0,02 ms | %99,9 |
| 10.000 | brute | 1,48 s / 0,00 ms | %99,9 | 38,20 s / 0,00 ms | %99,9 |
| 100.000 | brute | 105,05 s / 0,89 ms | %99,8 | 64,2 dk / 11,0 ms | %99,9 |

CPU süreleri tüm tekrarların toplamıdır; CPU % = (kullanıcı + sistem) / duvar süresi. %100 = bir çekirdeğin tamamı (makinede 12 iş parçacığı vardır).
<!-- /TABLO:CPU -->

**Yorum.** İki uygulama da **tek iş parçacıklıdır**; ölçüm sırasında CPU
kullanımı ≈%100 (tek çekirdek) çıkmıştır. 12 iş parçacıklı test makinesinde
bu, toplam kapasitenin ≈%8'idir. Sistem (çekirdek) CPU süresi hash modunda
yalnızca büyük N'de, bellek ayırma (sayfa hatası) nedeniyle görünür hale
gelir. Paralelleştirme potansiyeli bakımından iki dil farklıdır: C++'ta geniş
faz iş parçacıklarına bölünebilir; CPython 3.14'ün varsayılan derlemesinde
GIL (Global Interpreter Lock) nedeniyle saf Python iş parçacıkları aynı anda
yalnızca bir çekirdek kullanabilir — çok çekirdek için `multiprocessing` ya
da serbest iş parçacıklı (free-threaded) derleme gerekir.

### 4.10 Derleme ve hazırlık süresi

<!-- TABLO:DERLEME -->
| Adım | C++ (-O0) | C++ (-O2) | C++ (-O3 -march=native) | Python |
|---|---:|---:|---:|---:|
| Temiz derleme (bench + test) | 1,85 s | 2,35 s | 2,44 s | 42,1 ms (`compileall`) |
| Artımlı derleme (1 dosya değişti) | 950,8 ms | 1,34 s | 1,38 s | — (otomatik) |
| Çıktı boyutu (`collision_bench` / `.pyc`) | 211 KB | 64 KB | 67 KB | 47 KB |
| Yorumlayıcı başlangıcı | — | — | — | 8,99 ms |
| Süreç başlat + `import collision` (soğuk / sıcak) | — | — | — | 24,2 ms / 20,4 ms |

3 tekrar ortalaması; C++ tek iş parçacığıyla (`make -j1`) derlenmiştir.
<!-- /TABLO:DERLEME -->

**Optimizasyon düzeyinin çalışma süresine etkisi (C++):**

<!-- TABLO:OPT -->
| Ölçüm | -O0 | -O2 | -O3 -march=native | Python |
|---|---:|---:|---:|---:|
| Brute force, 10k | 1,66 s | 322,2 ms | 292,7 ms | 12,75 s |
| Hash, 10k | 3,70 ms | 2,31 ms | 1,96 ms | 25,3 ms |
| Hash, 1M | 1,04 s | 447,5 ms | 402,5 ms | 4,93 s |
<!-- /TABLO:OPT -->

**Yorum.**

- C++ bir "yaz → derle → çalıştır" döngüsü gerektirir: tek bir dosya
  değişikliğinde bile ≈1,4 s beklenir. Python'da bu adım yoktur; değişiklik
  anında çalıştırılabilir. Bu, geliştirme hızında Python lehine somut bir
  farktır.
- Ancak derleme bedeli bir kez ödenir: tek bir 1M nesnelik hash turunda
  C++'ın Python'a göre kazancı (≈4,5 s), temiz derleme süresinden büyüktür.
- **Optimizasyonsuz (-O0) C++ bile Python'dan 5–8× hızlıdır.** Yani farkın
  büyük kısmı derleyici optimizasyonlarından değil, **yürütme modelinden**
  (makine kodu ↔ bytecode yorumlama, değer tipleri ↔ kutulanmış nesneler)
  gelir. -O3, -O0'a göre brute force'ta ≈5,7×, hash'te ≈2,6× ek kazanç sağlar.

### 4.11 Python ısınma (warm-up) maliyeti

<!-- TABLO:ISINMA -->
| N | `import collision` | Sahne yükleme (dosya → nesneler) | İlk tur / ortalama (hash) |
|---:|---:|---:|---:|
| 1.000 | 11,7 ms | 3,51 ms | 2,36 ms / 2,35 ms |
| 10.000 | 11,7 ms | 5,35 ms | 24,9 ms / 25,3 ms |
| 100.000 | 11,7 ms | 45,1 ms | 333,1 ms / 346,3 ms |
| 500.000 | 11,6 ms | 251,7 ms | 2,21 s / 2,29 s |
| 1.000.000 | 12,5 ms | 559,6 ms | 4,86 s / 4,93 s |
<!-- /TABLO:ISINMA -->

CPython 3.14 varsayılan olarak JIT kullanmadığından ilk tur ile ortalama
arasında anlamlı fark yoktur (Java/C#/PyPy gibi JIT'li ortamlarda ilk tur
belirgin biçimde yavaş olurdu). Asıl başlangıç maliyeti 1M şeklin Python
nesnesi olarak oluşturulmasıdır (0,56 s, bir hash turunun ≈%11'i).

### 4.12 Literatürle karşılaştırma

| Kaynak | Ortam | N | Brute force | Spatial hash | Hızlanma |
|---|---|---:|---:|---:|---:|
| Bu çalışma | C++ / i5-12450H | 1.000 | 1,69 ms | 0,16 ms | 10,5× |
| Bu çalışma | Python / i5-12450H | 1.000 | 130,3 ms | 2,35 ms | 55× |
| Shendriks [5] | C# .NET 10 / i7-12700H | 1.000 | 1,88 ms | 0,39 ms | 4,8× |
| Bu çalışma | C++ / i5-12450H | 10.000 | 295,9 ms | 1,45 ms | 204× |
| Bu çalışma | Python / i5-12450H | 10.000 | 12,75 s | 25,3 ms | 504× |
| Raduacg [6] | GDScript (yorumlanan) | 10.000 | ~1.500 ms | 8–15 ms | ~100–187× |
| CST Solution [8] | JavaScript / Node 23, Apple M3 | 10.000 | 52,4 ms | 0,89 ms | ~59× |

- C# ile aynı sınıf donanımda brute force süresi C++ ile %11 içindedir
  (1,88 vs 1,69 ms) — ölçüm düzeneğimizin makul olduğunu gösterir.
- Yorumlanan GDScript'in 10k brute force süresi (~1,5 s) C++ (0,30 s) ile
  Python (12,7 s) arasındadır.
- Python/C++ oranımız (brute force'ta 37–77×), Pereira vd. [4]'nin Python/C
  için raporladığı ≈72× ortalamasıyla aynı mertebededir.

---

## 5. Sonuç

### 5.1 Hangi durumda hangi dil?

Amaç bir dili her alanda üstün ilan etmek değil, gereksinime göre seçim
yapabilmektir. Somut bulgularımıza göre:

| Gereksinim | Tercih | Gerekçe (bu çalışmadaki bulgu) |
|---|---|---|
| Gerçek zamanlı çalışma (ör. 60 FPS oyun, kare başına ≤16 ms) | **C++** | 100k nesnede hash turu C++'ta 19 ms, Python'da 346 ms. 16 ms bütçesine C++ ~80k, Python yalnızca ~6k nesneye kadar sığar. |
| Çok büyük sahne / sınırlı bellek (gömülü sistem, mobil, 1M+ nesne) | **C++** | Aynı sahne Python'da 3,3× daha fazla bellek ister (1M: 116 MB ↔ 387 MB). |
| Algoritma prototipleme, doğrulama, eğitim | **Python** | Derleme yok; çekirdek kod %18 daha kısa; bellek hatası imkânsız. Python'da yazdığımız sürüm C++ ile aynı sonucu ilk denemede verdi. |
| Ölçüm, analiz, görselleştirme, otomasyon betikleri | **Python** | Bu projedeki tüm grafik, tarama ve test altyapısı yalnızca Python standart kütüphanesiyle yazıldı. |
| Tek seferlik / küçük veri (≤10k nesne) toplu işler | **Python** yeterli | 10k nesnede hash turu 25 ms; kullanıcı farkı hissetmez. |
| Çok çekirdekli ölçekleme | **C++** | Saf CPython iş parçacıkları GIL nedeniyle tek çekirdekle sınırlı (Bölüm 4.9). |
| Hata maliyetinin yüksek olduğu, uzun ömürlü kod tabanı | **C++** (dikkatli) / **Python** (testlerle) | C++ tip hatalarını derleme anında yakalar ama bellek hatasına açıktır (ASan ile gerçek bir hata bulduk); Python bellek açısından güvenlidir ama tip/imza hatalarını çalışma zamanında gösterir. |

**En önemli bulgu:** Dil seçimi sabit bir çarpan (12–77×) etkisi yaparken
**algoritma seçimi karmaşıklık sınıfını** değiştirir. Python + doğru algoritma,
C++ + yanlış algoritmayı 100k nesnede 100 kat geçmektedir. Bu nedenle pratik
öneri: algoritmayı Python'da geliştir ve doğrula; performans darboğazı
kanıtlanırsa yalnızca sıcak döngüyü C++'a taşı (Python'un C eklentileri,
`pybind11` vb. bu karma modeli destekler).

### 5.2 Çalışmanın katkısı

⟨Grup olarak değerlendirmenizi yazın. Aşağıdaki maddeler taslaktır;
deneyiminize göre düzenleyin.⟩

- **Olumlu:** Aynı tasarımı iki dilde yazmak, soyut sınıf, sanal fonksiyon ve
  kapsülleme gibi kavramların "dil özelliği" ile "tasarım fikri" arasındaki
  farkını somutlaştırdı. Örneğin double dispatch, Python'da aşırı yükleme
  olmadığı için metot adlarının farklılaştırılmasını gerektirdi.
- **Olumlu:** Performans ölçümünün kendisinin bir mühendislik problemi olduğunu
  öğrendik: aynı girdiyi garanti etmek (ortak ikili sahne), aynı işi
  doğrulamak (aday sayısı), süreç başına bellek ölçmek ve O(N²) ölçümlerin
  pratik sınırlarını yönetmek gerekti.
- **Olumlu:** AddressSanitizer'ın C++ kodunda gerçek bir tanımsız davranışı
  yakalaması, C++'ta bellek güvenliğinin araç desteği olmadan ne kadar kırılgan
  olduğunu gösterdi.
- **Olumsuz / sınır:** Ölçümler tek bir makinede ve tek tip (seyrek, tekdüze)
  sahnede yapıldı; PyPy gibi JIT'li bir Python implementasyonu (test
  makinesinde kurulu değildi) denenmedi.

### 5.3 Sınırlar

- 500k ve 1M nesnede brute force ölçülmemiş, ekstrapole edilmiştir.
- Python yalnızca CPython ile ölçülmüştür. CPython, Python'un referans
  implementasyonu ve Linux dağıtımlarında/python.org kurulumunda gelen
  varsayılan yorumlayıcıdır; Python ekosistemi (NumPy vb.) de onun C
  arayüzüne dayanır. Bu yüzden "Python kullanan bir ekibin" gerçekçi
  karşılığıdır. JIT derleyicili PyPy test makinesinde kurulu değildi;
  bu tür sıkı döngülü saf Python kodunda farkı önemli ölçüde kapatabilir.
- Python bilinçli olarak **saf Python** yazılmıştır. NumPy ile vektörleştirme
  hız farkını büyük ölçüde kapatırdı, ancak şekil başına nesne ve sanal çağrı
  içeren OOP tasarımını ortadan kaldırarak karşılaştırmayı "dil" kıyasından
  "kütüphane" kıyasına çevirirdi.
- Sahne seyrek ve tekdüze dağılımlıdır; yoğun ya da kümelenmiş sahnelerde
  oranlar değişebilir.

---

## 6. Referanslar

[1] C. Ericson, *Real-Time Collision Detection*. Morgan Kaufmann, 2004
(Bölüm 7: Spatial Partitioning).

[2] M. Teschner, B. Heidelberger, M. Müller, D. Pomeranets, M. Gross,
"Optimized Spatial Hashing for Collision Detection of Deformable Objects,"
*Proc. Vision, Modeling, Visualization (VMV)*, 2003.

[3] L. Prechelt, "An Empirical Comparison of Seven Programming Languages,"
*IEEE Computer*, 33(10), s. 23–29, 2000.

[4] R. Pereira, M. Couto, F. Ribeiro, R. Rua, J. Cunha, J. P. Fernandes,
J. Saraiva, "Energy Efficiency across Programming Languages," *Proc. ACM
SIGPLAN Int. Conf. on Software Language Engineering (SLE)*, 2017.

[5] S. Hendriks, "Shmup Devlog #3 — Collisions," 2026.
<https://shendriks.dev/devlog/2d-shmup/0003-collisions>

[6] Raduacg, "Broadphase Collision (Spatial Hashing)",
game-mechanics-optimizations. <https://github.com/raduacg/game-mechanics-optimizations>

[7] m2-md, "Shaking Hands with Everyone — Broad-Phase Collision & Spatial
Hashing." <https://github.com/m2-md/broad-phase-collision-spatial-hash>

[8] CST Solution, "At how many objects does naive collision detection break?",
2026. <https://cstsolution.com/blog/collision-broadphase>

[9] J. Bruce, "Broad-Phase Collision Detection with CUDA," Carnegie Mellon
University, Bölüm 3. <https://cs.cmu.edu/~jbruce/thesis/chapters/thesis-ch03.pdf>

[10] Python Software Foundation, *The Python Language Reference — Data Model
(`__slots__`)* ve *The Python Standard Library — `abc`, `tracemalloc`,
`resource`*. <https://docs.python.org/3/>

[11] ISO/IEC 14882:2017, *Programming Languages — C++* (C++17); cppreference.com,
`std::unique_ptr`, `std::unordered_map`. <https://en.cppreference.com/>

### 6.1 Kod deposu

Tüm kaynak kodlar, ölçüm verileri (CSV), grafik üreticisi ve bu rapor:
<https://github.com/novaybo/2d-collision-detection>

### 6.2 Yapay zekâ araçlarının kullanımı

⟨Bu bölümü grubunuzun gerçek kullanımına göre tamamlayın. Aşağıdaki kısım,
bilinen kullanımı belgeleyen bir taslaktır.⟩

| Araç | Ne için | Nasıl |
|---|---|---|
| Claude Code (Anthropic, model: Claude Opus 5.5) | Python implementasyonunun C++ sürümünden çevrilmesi; Python testleri; ölçüm betikleri (`run_benchmarks.sh`, `measure_build_times.py`); CPU süresi ölçümünün iki benchmark'a eklenmesi; grafik üreticisine dil karşılaştırma grafiklerinin eklenmesi; README ve bu rapor taslağının yazılması | Terminalde çalışan ajan olarak depoda dosya okuyup yazdı, ölçümleri çalıştırdı. Üretilen kod, birim testleri ve iki dil arasında çarpışma/aday sayılarının birebir eşleşmesi ile doğrulandı. Rapordaki tüm sayılar depodaki CSV dosyalarından gelir. |
| ⟨C++ tarafında kullanılan araç(lar)⟩ | ⟨…⟩ | ⟨…⟩ |
| ⟨Fikir/kapsam belirleme için kullanılan araç⟩ | Proje tanımı, kapsam, sınıf tasarımı taslağı, deney planı | ⟨…⟩ |

Grup üyeleri, yapay zekâ çıktılarını ⟨nasıl gözden geçirdiğinizi, neleri
değiştirdiğinizi yazın⟩.

---

## 7. Ekler

### Ek A — Kod yapısı

Kodların tamamı GitHub deposundadır (Bölüm 6.1). Dosya düzeni:

| Bileşen | C++ | Python |
|---|---|---|
| AABB | `cpp/include/collision/aabb.hpp` | `python/collision/aabb.py` |
| Soyut şekil | `cpp/include/collision/shape.hpp` | `python/collision/shape.py` |
| Daire | `circle.hpp` + `cpp/src/circle.cpp` | `python/collision/circle.py` |
| Dikdörtgen | `rectangle.hpp` + `cpp/src/rectangle.cpp` | `python/collision/rectangle.py` |
| Spatial hash | `spatial_hash.hpp` + `cpp/src/spatial_hash.cpp` | `python/collision/spatial_hash.py` |
| Motor | `collision_engine.hpp` (şablon) + `.cpp` | `python/collision/collision_engine.py` |
| Sahne üretimi / CDW1 | `world.hpp` + `cpp/src/world.cpp` | `python/collision/world.py` (yalnızca okuma/yazma) |
| Benchmark | `cpp/app/benchmark.cpp` | `python/benchmark.py` |
| Testler | `cpp/tests/test_collision.cpp` | `python/tests/test_collision.py` |
| Tarama betiği | `cpp/run_benchmarks.sh` | `python/run_benchmarks.sh` |
| Derleme | `cpp/Makefile`, `cpp/CMakeLists.txt` | — |
| Ek | `cpp/app/animate.cpp` (SDL2 animasyon) | `report/plot_results.py`, `tools/measure_build_times.py` |

**Tekrar üretme:**

```bash
make -C cpp -j"$(nproc)" && make -C cpp test
python3 -m unittest discover -s python/tests
REPEAT=5 ./cpp/run_benchmarks.sh
REPEAT=5 BRUTE_REPEAT=3 ./python/run_benchmarks.sh
python3 tools/measure_build_times.py
python3 report/plot_results.py
```

### Ek B — Hücre boyutu taraması (C++)

Spatial hash'in tek ayar parametresi hücre boyutudur. Aynı sahnede yalnızca
`cellSize` değiştirilerek ölçülmüştür (`measurements/cell_sweep.csv`):

| Hücre | 100k: süre | 100k: aday | 100k: bellek | 1M: süre | 1M: aday | 1M: bellek |
|---:|---:|---:|---:|---:|---:|---:|
| 4 | 54,4 ms | 34.391 | 28,0 MB | 912,6 ms | 344.938 | 243,7 MB |
| 8 | 29,9 ms | 75.804 | 19,7 MB | 564,8 ms | 754.760 | 161,3 MB |
| **16** | **23,0 ms** | 205.139 | 15,2 MB | **497,9 ms** | 2.056.595 | 115,7 MB |
| 32 | 26,3 ms | 654.489 | 13,6 MB | 646,9 ms | 6.564.475 | 99,7 MB |

Küçük hücreler aday sayısını azaltır ama hücre/liste sayısını ve belleği
artırır; büyük hücreler aday sayısını patlatır. Bu seyrek sahnede 16 en iyi
dengedir.

![Şekil 4 — Hücre boyutunun süreye etkisi](figures/fig5_cell_time.png)

### Ek C — Ek grafikler

![Şekil 5 — Aday çift sayısı](figures/fig4_candidates_vs_n.png)

![Şekil 6 — C++: süre (brute ↔ hash)](figures/fig1_time_vs_n.png)

### Ek D — Canlı animasyon (C++ / SDL2)

Motorun aynı sınıfları, hareket eden 400 nesne üzerinde her karede geniş fazı
yeniden kurarak gerçek zamanlı olarak çalıştırılmıştır. Hash modunda kare
başına ≈674 aday testi yapılırken brute force modunda bu sayı 79.800'dür.

| Spatial hash | Brute force |
|---|---|
| ![](figures/animation_hash.png) | ![](figures/animation_brute.png) |

### Ek E — Ham veriler

| Dosya | İçerik |
|---|---|
| `measurements/cpp_results.csv` | C++ ana ölçümleri |
| `measurements/python_results.csv` | Python ana ölçümleri (+ ısınma, yığın, CPU sütunları) |
| `measurements/build_times.csv` | Derleme / import süreleri |
| `measurements/opt_levels.csv` | C++ optimizasyon düzeyleri |
| `measurements/cell_sweep.csv` | Hücre boyutu taraması |

---

## 8. Grup Üyelerinin Katkıları

⟨Her üyenin katkısını yazın.⟩

| Üye | Katkı |
|---|---|
| ⟨Ad Soyad 1⟩ | ⟨ör. C++ çekirdek sınıflar, spatial hash⟩ |
| ⟨Ad Soyad 2⟩ | ⟨ör. Python implementasyonu, testler⟩ |
| ⟨Ad Soyad 3⟩ | ⟨ör. ölçüm deneyleri, grafikler⟩ |
| ⟨Ad Soyad 4⟩ | ⟨ör. literatür taraması, rapor yazımı⟩ |
