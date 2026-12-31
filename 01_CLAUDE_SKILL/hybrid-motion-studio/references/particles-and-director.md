# Particle Engine dan Visual Director

`engine/assets/particles-engine.js` menggambar partikel ke satu Canvas. Gerak deterministik per seed sehingga hasil dapat diulang; tidak memerlukan library particle eksternal. Batasi density dan kecepatan untuk menjaga beban laptop.

| Preset | Mood/pemicu | Karakter |
|---|---|---|
| `ambient-dust` | refleksi, hikmah, syukur, tenang | butiran cahaya hangat perlahan |
| `digital-pulse` | teknologi, media sosial, data, notifikasi | titik/kotak digital dengan pulse kecil |
| `bokeh-night` | malam, hening, renungan, kontemplasi | bokeh lembut, gerak sangat lambat |
| `rain-mist` | haru, empati, hujan, suasana tenang | mist/rain halus dan tidak rapat |
| `rising-sparks` | motivasi, tekad, bangkit, aksi | spark naik pendek, bukan bara agresif |
| `sakura-petals` | harapan, awal baru, lembut | kelopak jatuh perlahan berayun |
| `starfield` | semesta, luas, renungan, takdir | bintang kecil berkelap-kelip pelan |
| `ember-glow` | perjuangan, tekad, hangat | bara bersinar naik, bukan api agresif |
| `tech-grid` | sistem, jaringan, kode, masa depan | kotak digital berdenyut presisi |
| `snow-soft` | sunyi, bersih, dingin, tenang | salju turun lambat dan halus |

Default density 0.32–0.48; batas validator 0.72. Untuk A-roll/teks padat gunakan 0.18–0.35. `particle_density: 0` menonaktifkan partikel. Jangan gunakan partikel kontras tinggi di belakang subtitle atau wajah.

`visual_director.apply(plan)` menambahkan `mode_visual`, `particles`, dan density di memori; tidak menimpa JSON sumber. Ia memakai isi `pilar`, `tema`, `judul`, dan `teks`, dengan nilai eksplisit dari Claude selalu diprioritaskan. Auto-director adalah fallback, bukan pengganti keputusan editorial.

Contoh per-scene:

```json
{"mode_visual":"B","particles":"rain-mist","particle_density":0.28}
```

Titik reset visual ±3 detik hanyalah micro-pulse kamera/partikel. Ia bukan pemotongan scene otomatis.
