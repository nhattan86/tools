"""UI strings ordered by language, checked as a matrix in tests."""

LANGS = [
    "English",
    "Tiếng Việt",
    "简体中文",
    "繁體中文",
    "日本語",
    "한국어",
    "Français",
    "Deutsch",
    "Español",
    "Português",
    "Русский",
    "العربية",
]
CODES = "en vi zh_CN zh_TW ja ko fr de es pt ru ar".split()
TABLE = """
full Full primary screen|Toàn màn hình chính|主屏幕全屏|主螢幕全螢幕|メイン画面全体|전체 기본 화면|Écran principal entier|Gesamter Hauptbildschirm|Pantalla principal completa|Tela principal inteira|Весь основной экран|كامل الشاشة الرئيسية
pdfimages PDF to images|PDF sang ảnh|PDF 转图片|PDF 轉圖片|PDFを画像に|PDF를 이미지로|PDF en images|PDF in Bilder|PDF a imágenes|PDF para imagens|PDF в картинки|تحويل PDF إلى صور
imgpdf Images to PDF|Ảnh sang PDF|图片转 PDF|圖片轉 PDF|画像をPDFに|이미지를 PDF로|Images en PDF|Bilder in PDF|Imágenes a PDF|Imagens para PDF|Фото в PDF|صور إلى PDF
split Extract pages|Tách trang PDF|提取页面|擷取頁面|ページを抽出|페이지 추출|Extraire des pages|Seiten extrahieren|Extraer páginas|Extrair páginas|Извлечь страницы|استخراج الصفحات
compress Compress PDF|Nén PDF|压缩 PDF|壓縮 PDF|PDF圧縮|PDF 압축|Compresser le PDF|PDF verkleinern|Comprimir PDF|Comprimir PDF|Сжать PDF|ضغط PDF
convert Convert image|Đổi định dạng ảnh|转换图片|轉換圖片|画像変換|이미지 변환|Convertir une image|Bild konvertieren|Convertir imagen|Converter imagem|Конвертер фото|تحويل الصورة
blur Blur image|Làm mờ ảnh|模糊图片|模糊圖片|画像をぼかす|이미지 흐림|Flouter une image|Bild weichzeichnen|Difuminar imagen|Desfocar imagem|Размыть фото|تمويه الصورة
cutout Remove background|Tách nền ảnh|移除背景|移除背景|背景を削除|배경 제거|Détourer|Hintergrund löschen|Quitar fondo|Remover fundo|Удалить фон|إزالة الخلفية
mask Blur video|Che vùng video|视频模糊|影片模糊|動画をぼかす|동영상 흐림|Flouter une vidéo|Video verpixeln|Difuminar vídeo|Desfocar vídeo|Размыть видео|تمويه الفيديو
frames Extract frames|Trích khung hình|提取帧|擷取影格|フレーム抽出|프레임 추출|Extraire des images|Frames extrahieren|Extraer fotogramas|Extrair quadros|Извлечь кадры|استخراج الإطارات
camera Record webcam|Ghi webcam|摄像头录像|攝影機錄影|カメラ録画|웹캠 녹화|Filmer par webcam|Webcam aufnehmen|Grabar cámara|Gravar webcam|Веб-камера|تسجيل الكاميرا
screen Record screen|Quay màn hình|屏幕录制|螢幕錄影|画面収録|화면 녹화|Filmer l’écran|Bildschirmaufnahme|Grabar pantalla|Gravar tela|Запись экрана|تسجيل الشاشة
download Download video|Tải video|下载视频|下載影片|動画の保存|동영상 다운로드|Télécharger|Video laden|Descargar vídeo|Baixar vídeo|Скачать видео|تحميل الفيديو
password Password generator|Tạo mật khẩu|密码生成器|密碼產生器|パスワード生成|비밀번호 생성|Mot de passe|Passwortgenerator|Crear contraseña|Gerar senha|Генератор паролей|مولد كلمات المرور
all All tools|Tất cả công cụ|全部工具|所有工具|全ツール|전체 도구|Tous les outils|Alle Werkzeuge|Herramientas|Ferramentas|Инструменты|كل الأدوات
images Images|Hình ảnh|图像|圖片|画像|이미지|Images|Bilder|Imágenes|Imagens|Изображения|الصور
video Video|Video|视频|影片|動画|동영상|Vidéo|Video|Vídeo|Vídeo|Видео|الفيديو
search Search tools|Tìm công cụ|搜索工具|搜尋工具|ツールを検索|도구 검색|Rechercher|Suchen|Buscar|Pesquisar|Поиск|بحث
auto System|Hệ thống|系统|系統|システム|시스템|Système|System|Sistema|Sistema|Система|النظام
dark Dark|Tối|深色|深色|ダーク|어둡게|Sombre|Dunkel|Oscuro|Escuro|Тёмная|داكن
light Light|Sáng|浅色|淺色|ライト|밝게|Clair|Hell|Claro|Claro|Светлая|فاتح
open Open file|Mở tệp|打开文件|開啟檔案|ファイルを開く|파일 열기|Ouvrir|Öffnen|Abrir|Abrir|Открыть|فتح ملف
drop Drop files here|Thả tệp vào đây|拖放文件|拖放檔案|ここにドロップ|파일 끌어놓기|Déposer ici|Dateien ablegen|Suelta archivos|Solte os arquivos|Перетащите файлы|أسقط الملفات هنا
run Start|Bắt đầu|开始|開始|開始|시작|Démarrer|Start|Iniciar|Iniciar|Начать|ابدأ
stop Stop|Dừng|停止|停止|停止|중지|Arrêter|Stopp|Detener|Parar|Стоп|إيقاف
pause Pause|Tạm dừng|暂停|暫停|一時停止|일시 정지|Pause|Pause|Pausa|Pausar|Пауза|إيقاف مؤقت
resume Resume|Tiếp tục|继续|繼續|再開|계속|Reprendre|Fortsetzen|Continuar|Continuar|Продолжить|متابعة
save Save as|Lưu thành|另存为|另存新檔|保存|저장|Enregistrer|Speichern|Guardar|Salvar|Сохранить|حفظ
cancel Cancel|Hủy|取消|取消|キャンセル|취소|Annuler|Abbrechen|Cancelar|Cancelar|Отмена|إلغاء
copy Copy|Sao chép|复制|複製|コピー|복사|Copier|Kopieren|Copiar|Copiar|Копировать|نسخ
done Done|Hoàn tất|完成|完成|完了|완료|Terminé|Fertig|Listo|Concluído|Готово|تم
pages Pages|Trang|页码|頁碼|ページ|페이지|Pages|Seiten|Páginas|Páginas|Страницы|الصفحات
clear Clear|Xóa vùng|清除|清除|クリア|지우기|Effacer|Leeren|Borrar|Limpar|Очистить|مسح
color Solid color|Tô màu|纯色|純色|単色|단색|Couleur|Farbe|Color|Cor|Цвет|لون
drag Drag to select regions|Kéo để chọn vùng|拖动选择区域|拖曳選取區域|ドラッグして選択|드래그하여 선택|Tracer des zones|Bereiche aufziehen|Dibuja las áreas|Arraste para marcar|Выделите области|اسحب لتحديد المناطق
settings Settings|Cài đặt|设置|設定|設定|설정|Réglages|Einstellungen|Ajustes|Ajustes|Настройки|الإعدادات
updates Check for updates|Kiểm tra cập nhật|检查更新|檢查更新|更新を確認|업데이트 확인|Mises à jour|Updates suchen|Buscar actualizaciones|Ver atualizações|Проверить обновления|تحقق من التحديثات
daily Check daily|Kiểm tra mỗi ngày|每日检查|每天檢查|毎日確認|매일 확인|Vérifier chaque jour|Täglich prüfen|Comprobar a diario|Verificar diariamente|Ежедневно|تحقق يوميًا
motion Motion|Chuyển động|动效|動態|モーション|모션|Animations|Animation|Animación|Animação|Анимация|حركة
latest Up to date|Đã cập nhật|已是最新|已是最新|最新版です|최신 버전|À jour|Aktuell|Al día|Atualizado|Актуально|محدث
error Could not complete|Không thể hoàn tất|无法完成|無法完成|処理できません|실패|Échec|Fehler|Error|Erro|Ошибка|تعذر الإكمال
history History|Lịch sử|历史|歷史|履歴|기록|Historique|Verlauf|Historial|Histórico|История|السجل
playlist Playlist|Danh sách phát|播放列表|播放清單|再生リスト|재생목록|Liste de lecture|Wiedergabeliste|Lista|Lista|Плейлист|قائمة تشغيل
model Download model?|Tải mô hình?|下载模型？|下載模型？|モデルを取得？|모델 다운로드?|Télécharger le modèle ?|Modell laden?|¿Descargar modelo?|Baixar modelo?|Скачать модель?|تنزيل النموذج؟
install Install update?|Cài bản cập nhật?|安装更新？|安裝更新？|更新を適用？|업데이트 설치?|Installer ?|Installieren?|¿Instalar?|Instalar?|Установить?|تثبيت التحديث؟
"""
data = {
    line.split(" ", 1)[0]: line.split(" ", 1)[1].split("|")
    for line in TABLE.strip().splitlines()
}
