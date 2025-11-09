import sys, os
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont, ImageWin
import arabic_reshaper
from bidi.algorithm import get_display
import win32print
import win32ui


def resource_path(relative_path):
    """إرجاع المسار الصحيح للملفات سواء أثناء التطوير أو بعد التحويل إلى exe"""
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)


def arabic_text(txt):
    return get_display(arabic_reshaper.reshape(txt))


def print_pos_receipt(id_etudiant, student_name, group_name, amount, remaining, num_copies=3):
    """
    num_copies: عدد مرات الطباعة
    """
    try:
        width = 580
        y = 30
        padding = 25  

        font_path = resource_path("Amiri-Regular.ttf")
        logo_path = resource_path("logo.bmp")

        if not os.path.exists(font_path):
            raise FileNotFoundError("❌ لم يتم العثور على الخط Amiri-Regular.ttf")

        font_title = ImageFont.truetype(font_path, 32)
        font_med = ImageFont.truetype(font_path, 28)

        # إنشاء صورة الإيصال مرة واحدة (حتى لا نعيد الرسم في كل نسخة)
        img = Image.new("RGB", (width, 2500), "white")
        draw = ImageDraw.Draw(img)

        # --- Logo ---
        if os.path.exists(logo_path):
            logo = Image.open(logo_path).convert("RGBA")
            max_logo_width = width - 60
            if logo.width > max_logo_width:
                ratio = max_logo_width / logo.width
                logo = logo.resize((int(logo.width * ratio), int(logo.height * ratio)), Image.LANCZOS)
            x_logo = (width - logo.width) // 2
            img.paste(logo, (x_logo, y), logo)
            y += logo.height + padding

        # --- Header ---
        title1 = arabic_text("مركز المستقبل للتعليم و اللغات")
        w = draw.textlength(title1, font=font_title)
        draw.text(((width - w) / 2, y), title1, fill="black", font=font_title)
        y += 50

        title2 = "Future Centre for Training"
        w = draw.textlength(title2, font=font_title)
        draw.text(((width - w) / 2, y), title2, fill="black", font=font_title)
        y += 50

        draw.line((25, y, width - 25, y), fill="black", width=2)
        y += 30

        # --- Payment Info ---
        info_data = [
            f"التاريخ: {datetime.now().strftime('%Y/%m/%d %H:%M')}",
            f"رقم التسجيل: {id_etudiant}",
            f"الطالب: {student_name}",
            f"الفوج: {group_name}",
            f"المبلغ المدفوع: {amount:,.2f} دج",
            f"المستحقات الباقية: {remaining:,.2f} دج",
        ]

        for line in info_data:
            text = arabic_text(line)
            w = draw.textlength(text, font=font_title)
            draw.text((width - w - 35, y), text, fill="black", font=font_title)
            y += 55  

        draw.line((25, y, width - 25, y), fill="black", width=2)
        y += 40

        # --- Footer ---
        footer_lines = [           
            arabic_text("منطقة أ1 رقم 12 طريق تنس بالقرب من الحماية المدنية "),
            arabic_text("الطابق الثاني - الشطية - الشلف"),
            arabic_text("futur.center.for.training@gmail.com"),
            arabic_text("0799935885 / 0659610008"),
            arabic_text("أبناؤكم أمانة"),
        ]

        for line in footer_lines:
            w = draw.textlength(line, font=font_med)
            draw.text(((width - w) / 2, y), line, fill="black", font=font_med)
            y += 40

        img = img.crop((0, 0, width, y + 40))
        temp_path = os.path.join(os.getcwd(), "temp_receipt.bmp")
        img.save(temp_path)

        # --- Print multiple copies ---
        for copy_num in range(num_copies):
            print(f"🖨️ طباعة النسخة رقم {copy_num + 1} من {num_copies}")
            printer_name = win32print.GetDefaultPrinter()
            hprinter = win32print.OpenPrinter(printer_name)
            hdc = win32ui.CreateDC()
            hdc.CreatePrinterDC(printer_name)
            hdc.StartDoc("Receipt")
            hdc.StartPage()

            bmp = Image.open(temp_path)
            dib = ImageWin.Dib(bmp)
            dib.draw(hdc.GetHandleOutput(), (0, 0, bmp.width, bmp.height))

            hdc.EndPage()
            hdc.EndDoc()
            hdc.DeleteDC()

            # --- قص الورقة بعد كل نسخة ---
            CUT = b'\x1d\x56\x00'  # Full cut
            try:
                hPrinter = win32print.OpenPrinter(printer_name)
                hJob = win32print.StartDocPrinter(hPrinter, 1, ("Cut", None, "RAW"))
                win32print.StartPagePrinter(hPrinter)
                win32print.WritePrinter(hPrinter, CUT)
                win32print.EndPagePrinter(hPrinter)
                win32print.EndDocPrinter(hPrinter)
                win32print.ClosePrinter(hPrinter)
            except Exception as e:
                print(f"⚠️ لم يتم تنفيذ القص: {e}")

            win32print.ClosePrinter(hprinter)

        os.remove(temp_path)

    except Exception as e:
        print(f"❌ خطأ أثناء الطباعة: {e}")
