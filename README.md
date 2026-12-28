# Satranç Skor Takip Paneli · v8

Canlı satranç yayınları için OBS ile çalışan, yerel skor ve yayın görünümü kontrol paneli.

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

## Kurulum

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
