# Skor Masası · V10

OBS için yerel satranç skor paneli. Başlangıçta örnek puanlar gösterilir. Yayın öncesinde doğru turnuvayı seçip **Kontrol et** ile veriyi doğrula.

## Kurulum

1. Windows x64 taşınabilir paketini yazılabilir bir klasöre tamamen çıkar. **SkorPaneli.exe** dosyasını aç. Paket Python 3.12.10 içerir ve imzasızdır. GitHub kaynak kodu arşivini kullanıyorsan bilgisayarında Python 3 kurulu olmalı. Windows'ta BASLAT.bat, macOS veya Linux'ta `python3 server.py` ile başlat.
2. Kontrol paneli http://127.0.0.1:8765/panel adresinde açılır. OBS'de istersen özel tarayıcı paneli olarak da ekleyebilirsin.
3. OBS Tarayıcı kaynağına http://127.0.0.1:8765/overlay adresini ekle. Varsayılan şerit 800 × 144 piksel. Sahne modunda 1920 × 1080 kullan. Sunucuyu yayın boyunca açık tut.
4. Eski sürümden geçerken önce eski sunucuyu kapat. skorlar.json dosyası ile logos klasörünü yedekle, yeni klasöre kopyala ve panel ile OBS kaynağını yenile. V9 profil JSON dosyaları içe aktarılabilir. Dosya biçimi uyumluluk için 9 olarak kalır.

## Yayın iş akışı

Efektleri dene, örnek puan artışlarını ve açıksa son maç işaretlerini sadece önizlemede gösterir. Puan animasyonu açıkken artış miktarı puanın sağındaki sabit alanda belirip kaybolur. Efekt kapalıysa test sırasında artış geçici olarak puanın yerinde görünür. Doğrulanmış sonuçlarda yeşil +1 galibiyet, sarı +0,5 beraberlik ve kırmızı 0 mağlubiyet anlamına gelir. Manuel değişiklikler maç sonucu sayılmaz. Test kendiliğinden biter veya Testi bitir ile kapanır. Taslak, kayıtlı puanlar ve OBS yayını değişmez.

Önizlemenin üstündeki Şeffaf zemin seçeneği düz veya gradyan arka planı ve çizgileri kaldırır. Kapatınca önceki zemin ve opaklık ayarları geri gelir. Orta yazıları gizle ve Logoyu gizle, başlıkları ve görseli silmeden saklar. Yatay şeritte ortadaki boşluğu başka bir OBS logosu için kullanabilirsin. Boşluğu da kaldırmak için Görünüm → Başlık ve logo → Orta bölümü göster seçeneğini kapat. Değişiklikleri Yayına uygula ile kaydet.

- Panel teması üstteki menüden seçilir. Açık, Karanlık, Gradyan, Modern veya Orman seçimi aynı tarayıcıda hatırlanır. OBS görünümünü etkilemez.
- Skorlar sekmesinde isimlere tıklayarak oyuncu bilgilerini düzenle. Manuel puan girişi otomatik kontrolü taslakta kapatır. **Yayına uygula** ayarları ve puanları kaydeder. İptal, kaydedilmemiş değişiklikleri siler.
- **Kontrol et** taslağı da kaydeder ve seçili turnuvanın yayımlanan sonuçlarını doğrudan yayına aktarır. Başarılı kontrol sonrası Listede ara ile ülke, unvan, FIDE ID, isim ve puan aralığına göre filtrele. En çok 16 oyuncu eklenebilir.
- Yerleşim sekmesinde kompakt şeridi veya tam sahneyi seç. Sahne modunda paneli sürükle ve köşeden boyutlandır. Çakışma kontrolü için bir ekran görüntüsü yükleyebilirsin. Bu görüntü sadece tarayıcıda kalır. Bileşen ayarları isim, puan, bayrak, sonuç, başlık, alt başlık ve logo için ayrı konum ve boyut sağlar. Büyük kaydırmalar metni kırpabilir.
- Görünüm sekmesinde Klasik, Minimal, Modern, Dikey, Gece, Okyanus, Kâğıt, Füme ve Bordo stilleri bulunur. Dikey şablon sahne moduna geçer. Renkler ve zemin altında iki renkli gradyan ayarlanabilir. Özel logo PNG, JPEG veya WebP olarak en fazla 2 MB olabilir. Sıfırla oyuncu listesini ve puanları korur.
- Son maç varsayılan olarak kapalıdır. Açıp kaynak kontrolü yapınca yalnızca eşleşen kesinleşmiş Lichess maçları için sonuç gösterilir. Puan farkından sonuç tahmini yapılmaz.
- Kaynak sekmesinde otomatik kontrolü açabilir, 10/15/30/60 saniye aralığı seçebilir, kaynak durumunu inceleyebilir veya 20 özel turnuva ekleyebilirsin. Chess-Results bağlantısını ya da numarasını ve varsa aynı turnuvanın Lichess yayın adresini gir. Her turnuva kendi profilinde saklanır. Yeni profil mevcut görünüm ile oyuncuları kopyalar ve sıfır puanla manuel modda başlar.
- Kaynak → Yayın profilleri altında JSON içe ve dışa aktarımı tüm profilleri, oyuncuları, puanları ve kullanılan logoları kapsar. İçe aktarma tüm profilleri taslakta değiştirir ve otomatik kontrolü kapatır. Önce yedek al.
- Geçmişte turnuva başına son 30 skor veya oyuncu listesi değişikliği tutulur. Geri alma oyuncuları ve puanları geri yükler ve otomatik güncellemeyi durdurur.

## Veri kaynakları ve sınırlar

Chess-Results resmî tabloyu ve başlangıç listesini sağlar. Panel uzun listelerin tamamını talep eder. Kısmi olduğu tespit edilen listeler yokluk kanıtı sayılmaz. Oyuncunun FIDE ID'si girilmişse kaynakta doğrulanması gerekir. Aksi durumda benzersiz tam ad kullanılır. Listede bulunma, masada oynama garantisi vermez. Eşleşmeyen isimlerin önceki puanı korunur. İstersen Kaynak sekmesinden listede bulunmayanları gizleyebilirsin.

Lichess'in numaralı turlarındaki tamamlanmış oyunlar yalnızca resmî tablodan sonraki tek tur için puana eklenir. Kaynakların gecikmesi, eksik masalar, ad yazımları ve hız sınırları anlık sonucu etkiler. Manuel kontrolün ardından 10 saniye bekleme vardır. Otomatik modda puan tablosu en az 25 saniye ve başlangıç listesi 120 saniye önbelleğe alınır. Kaynak durumunda son okuma ve varsa kaynağın yayın zamanı ayrı gösterilir.

Yerel sunucu yalnızca 127.0.0.1 adresinde çalışır. Python standart kütüphanesini kullanır. Hesap veya API anahtarı gerekmez. Çevrimdışı testler için `python -m unittest -v test_server.py` çalıştır. Windows paketini yeniden oluşturmak için Python ve PATH üzerinde Zig 0.13.0 ile `python build_windows.py` kullan.

Yazı tipi lisansları fonts klasöründe, bayrak lisansı FLAGS-LICENSE.txt dosyasındadır. Bu bağımsız proje FIDE, Chess.com, Chess-Results veya Lichess'in resmî ürünü değildir.
