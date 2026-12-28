# Satranç Skor Takip Paneli · v9

Canlı satranç yayınları için OBS ile çalışan, yerel skor ve yayın görünümü kontrol paneli.

## V9 ile yayın hazırlama

Windows x64 taşınabilir pakette ZIP'in tamamını yazılabilir bir klasöre çıkar ve SkorPaneli.exe dosyasına çift tıkla. Pakette Python 3.12.10 çalışma ortamı bulunur. Sunucunun konsolunu yayın boyunca açık tut. Uygulama imzasızdır. GitHub kaynak arşivini kullananlar için Python ile kurulum aşağıdadır.

- **Yerleşim**. Kompakt şerit varsayılan ayardır. Sahne modunda OBS tarayıcı kaynağını 1920 × 1080 yap. Paneli sürükle veya sağ alt köşeden boyutlandır. Ekran görüntüsü eklersen düzenleyicide çakışmaları gözle kontrol edebilirsin. Referans görseli kaydedilmez, OBS'ye gönderilmez. Diğer OBS kaynakları bağımsız kalır.
- **Görünüm**. Klasik, Modern, Minimal ve Dikey şablonları deneyebilirsin. Bileşen menüsünden isim, puan, bayrak, sonuç, başlık, alt başlık veya logonun boyut ve kaydırma ayarlarını seç. Büyük kaydırmalar içeriği kırpabilir. Sonucu önizlemede kontrol edip Yayına uygula düğmesine bas.
- **Efektler**. Puan artışını renkli vurgu veya kaydırmayla göster. Son maç simgeleri yalnızca Lichess'te tanınan tamamlanmış oyunlar için hesaplanır. Sonuç seçeneğini açtıktan sonra kaynak kontrolünü çalıştır. Sadece puan tablosu olan etkinliklerde sonuç tahmin edilmez. Bu seçenekler ilk açılışta kapalıdır.
- **Oyuncu arama**. Önce Oyuncuları ve skorları kontrol et düğmesini kullan. Oyuncular bölümünde turnuva listesini aç, isim veya FIDE ID ile ara. Federasyon, unvan ve puan aralığıyla filtreleyip tek tek ya da toplu ekle. Profil başına en fazla 16 oyuncu gösterilir.
- **Bağlantı**. Panel son tablo ve liste alım zamanını, varsa Lichess denemelerinin süresini ve hatalarını gösterir. Bunlar maçın bitişinden yayına kadar geçen süreyi ölçmez.
- **Geçmiş**. Her turnuvada son 30 oyuncu listesi veya skor değişikliği yerel olarak saklanır. Geri alma bir önceki listeyi ve puanları yükleyip otomatik takibi durdurur. Taslağı önce kaydet veya yenileyerek iptal et.
- **Profil aktarımı**. Dışa aktarılan JSON dosyası tüm turnuva ayarlarını, oyuncuları, puanları ve kullanılan özel logoları içerir. Paylaşmadan önce içeriği kontrol et. İçe aktarma tüm profilleri taslakta değiştirir ve otomatik kontrolü kapatır. Önce kendi yedeğini al. Skor geçmişi aktarılmaz.

V8'den geçerken eski sunucuyu kapat, skorlar.json ve logos klasörünü yedekle ve yeni klasöre kopyala. Panel ve OBS tarayıcı kaynağını yenile.

## Özellikler

- OBS Tarayıcı Kaynağı için şeffaf, boyutu ayarlanabilir skor şeridi.
- Manuel puan düzenleme, oyuncu ekleme/çıkarma ve yayına göndermeden önce önizleme.
- İstanbul 2026 Rapid Open ve Blitz Open için Chess-Results ve Lichess yayınlarından otomatik skor kontrolü.
- İsteğe bağlı Chess-Results turnuvası ekleme (en fazla 20), Lichess yayın bağlantısıyla destekleme. Her turnuva ayrı oyuncu, puan ve görünüm profiline sahiptir.
- Katılımcı listesi doğrulaması: FIDE ID veya benzersiz tam ad, oyuncu başına eşleşme durumu ve doğrulanmış eksikleri gizleme seçeneği.
- İsteğe bağlı ülke bayrakları: kaynak federasyonundan otomatik, elle seçilen ülke veya bayraksız; varsayılan kapalı.
- 10, 15, 30 veya 60 saniyelik canlı kontrol aralığı, tek seferlik manuel kaynak kontrolü.
- Eşit skorlu oyuncuları gruplama; alt satıra bölme veya kayan yazı.
- 7 yazı tipi seçeneği, renkler, saydamlık, şerit ve yazı boyutu.
- Orta başlık, alt başlık ve görsel ayrı ayrı değiştirilebilir/gizlenebilir. PNG, JPEG ve WebP logo yükleme; logo boyutu, orta bölüm genişliği ve ayırıcı çizgiler.
- Varsayılan görünüme dönme; oyuncular, skorlar ve canlı veri ayarları korunur.

## Kaynak koddan kurulum

1. GitHub'da **Code → Download ZIP** ile dosyaları indir ve tamamen çıkar.
2. Python 3 kurulu olmalı. Windows'ta `BASLAT.bat` dosyasını aç. Linux/macOS'ta proje klasöründe `python3 server.py` çalıştır.
3. Kontrol panelini aç: http://127.0.0.1:8765/panel
4. OBS'de **Kaynaklar → + → Tarayıcı** ekle. Adres: http://127.0.0.1:8765/overlay
5. Varsayılan kaynak boyutu 800 × 144 px; panelden şerit boyutu değiştirilebilir.

İstersen kontrol panelini OBS'de özel tarayıcı paneli (Custom Browser Dock) olarak da ekleyebilirsin. Yayın sırasında sunucuyu açık tut.

## Başka bir turnuvayı takip etmek

1. Canlı veri bölümünde **Özel turnuva ekle / düzenle** alanını aç; adı ve Chess-Results turnuva bağlantısını (veya tnr numarasını) gir.
2. Aynı turnuvanın Lichess yayın bağlantısı varsa isteğe bağlı olarak ekle. Canlı ek puanlar yalnızca okunabilen, numaralandırılmış turlar ve tamamlanan oyunlar için hesaplanır.
3. **Turnuvayı ekle / kaydet**, sonra **Yayına uygula** düğmelerini kullan. Yeni turnuva mevcut oyuncuları ve görünümü örnek olarak kopyalar, puanları sıfırlar ve otomatik modu kapatır. Daha önce kaydedilen profiller kendi ayarlarıyla açılır.
4. Oyuncu başına kaynakta yayımlanan tam adı veya mümkünse FIDE ID'yi gir; **Oyuncuları ve skorları kontrol et** düğmesine bas. FIDE ID girildiğinde bu kimliğin kaynakta doğrulanması gerekir; ID yayımlanmıyorsa alanı boş bırakarak benzersiz tam adla dene.
5. Oyuncunun katılım durumu kartında görünür. “Bulundu” yayımlanan katılımcı/puan listesinde yer aldığını belirtir; aktif olarak masada oynadığını veya çekilmediğini garanti etmez. “Listede yok” yalnızca okunabilen tam başlangıç listesine dayanır; eksik veya belirsiz kaynakta kesin yokluk çıkarımı yapılmaz.
6. İstersen **Listede bulunamayan oyuncuları yayında gizle** seçeneğini aç. Son doğrulanmış durum, erişim sorununda korunabilir.
7. Bayrakları açmak için Görünüm bölümünde ülke bayraklarını göster seçeneğini işaretle. Her oyuncu için otomatik, ülke veya bayraksız seçilebilir. Bayrak çizimleri yerel dosyadan yüklenir, harici istek gerektirmez.

## Veri ve güvenlik

Python standart kütüphanesiyle çalışır; ek Python paketi, hesap veya API anahtarı gerektirmez. Sunucu yalnızca `127.0.0.1` adresini dinler. Otomatik güncelleme ve manuel kaynak kontrolü Chess-Results ve Lichess'e istek gönderir. Puanlar kaynakların yayımladığı sonuçlara bağlı olduğundan gecikme veya eksik veri yaşanabilir. İlk açılıştaki örnek skorlar canlı veri değildir; güncel skorları almak için otomatik güncellemeyi aç veya kaynak kontrolünü başlat.

Ayarlar ve skorlar yerel `skorlar.json` dosyasında, yüklenen görseller `logos/` klasöründe kalır. Bu dosya ve klasör depoya dahil edilmez. Önizleme değişiklikleri **Yayına uygula** düğmesiyle OBS'ye gönderilir. Görünümü sıfırlama, mevcut oyuncuları ve skorları değiştirmez.

Yazı tiplerinin lisansları `fonts/` klasöründedir. Yerel bayrak çizimlerinin lisansı `FLAGS-LICENSE.txt` dosyasındadır. Çevrimdışı regresyon testleri: `python -m unittest -v test_server.py`. Testler yapay turnuva verileriyle çalışır, gerçek kaynak bağlantısı veya yayın zamanlaması garantisi vermez. Bu araç bağımsız bir projedir; FIDE, Chess.com, Chess-Results veya Lichess tarafından resmî olarak sunulan bir uygulama değildir.
