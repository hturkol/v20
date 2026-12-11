# -*- coding: utf-8 -*-
"""Generates one Turkish user-guide PDF per custom addon into this folder.

Run:  python docs/generate_guides.py
Requires: fpdf2  (pip install fpdf2)
"""
import os

from fpdf import FPDF

FONT_DIR = r"C:\Windows\Fonts"
OUT_DIR = os.path.dirname(os.path.abspath(__file__))

BRAND = (35, 70, 110)
BRAND_LIGHT = (210, 225, 240)
TEXT = (30, 30, 30)
MUTED = (110, 110, 110)


class Guide(FPDF):
    def __init__(self, title, module_label):
        super().__init__(format="A4")
        self.title = title
        self.module_label = module_label
        self.add_font("Arial", "", os.path.join(FONT_DIR, "arial.ttf"))
        self.add_font("Arial", "B", os.path.join(FONT_DIR, "arialbd.ttf"))
        self.add_font("Arial", "I", os.path.join(FONT_DIR, "ariali.ttf"))
        self.set_auto_page_break(True, margin=16)
        self.set_margins(16, 16, 16)

    def header(self):
        if self.page_no() == 1:
            self.set_fill_color(*BRAND)
            self.rect(0, 0, 210, 44, "F")
            self.set_xy(16, 9)
            self.set_text_color(255, 255, 255)
            self.set_font("Arial", "B", 21)
            self.cell(0, 9, self.title, new_x="LMARGIN", new_y="NEXT")
            self.set_font("Arial", "", 11)
            self.set_text_color(*BRAND_LIGHT)
            self.cell(0, 6, self.module_label + "  •  Kullanıcı Kılavuzu",
                      new_x="LMARGIN", new_y="NEXT")
            self.set_y(52)
        else:
            self.set_fill_color(*BRAND)
            self.rect(0, 0, 210, 9, "F")
            self.set_xy(16, 1.8)
            self.set_text_color(255, 255, 255)
            self.set_font("Arial", "B", 8)
            self.cell(0, 5, self.title + "  —  " + self.module_label)
        self.set_text_color(*TEXT)

    def footer(self):
        self.set_y(-13)
        self.set_font("Arial", "I", 8)
        self.set_text_color(*MUTED)
        self.cell(0, 5, self.title + "  •  Sayfa " + str(self.page_no()),
                  align="C")
        self.set_text_color(*TEXT)

    # ---- body helpers -------------------------------------------------
    def intro(self, text):
        self.set_font("Arial", "", 10.5)
        self.multi_cell(0, 5.6, text)
        self.ln(3)

    def blocks(self, blocks):
        step_no = 0
        for kind, text in blocks:
            if kind == "h":
                step_no = 0
                self.ln(2)
                self.set_font("Arial", "B", 12.5)
                self.set_text_color(*BRAND)
                self.multi_cell(0, 6.5, text)
                self.set_draw_color(*BRAND)
                self.line(self.l_margin, self.get_y(), self.w - self.r_margin,
                          self.get_y())
                self.ln(2)
                self.set_text_color(*TEXT)
            elif kind == "step":
                step_no += 1
                self.set_font("Arial", "B", 10)
                self.set_text_color(*BRAND)
                self.cell(9, 5.5, str(step_no) + ".",
                          new_x="RIGHT", new_y="TOP")
                self.set_font("Arial", "", 10)
                self.set_text_color(*TEXT)
                self.multi_cell(0, 5.5, text,
                                new_x="LMARGIN", new_y="NEXT")
                self.ln(0.8)
            elif kind == "bullet":
                step_no += 1
                self.set_font("Arial", "B", 10)
                self.set_text_color(*BRAND)
                self.cell(9, 5.5, "•",
                          new_x="RIGHT", new_y="TOP")
                self.set_font("Arial", "", 10)
                self.set_text_color(*TEXT)
                self.multi_cell(0, 5.5, text,
                                new_x="LMARGIN", new_y="NEXT")
                self.ln(0.4)
            elif kind == "note":
                self.set_font("Arial", "I", 9.5)
                self.set_text_color(*MUTED)
                self.multi_cell(0, 5, "Not: " + text)
                self.set_text_color(*TEXT)
                self.ln(2)
            elif kind == "p":
                self.set_font("Arial", "", 10)
                self.multi_cell(0, 5.5, text)
                self.ln(1)


# ---------------------------------------------------------------------
# Content
# ---------------------------------------------------------------------

def doc_partner_products():
    pdf = Guide("Müşteri Ürünleri", "Partner Products")
    pdf.add_page()
    pdf.intro(
        "Bu modül, her müşterinin hangi ürünlere sahip olduğunu veya "
        "ilgili olduğunu takip etmenizi sağlar. Ürünleri gruplar "
        "halinde tanımlayıp müşterilere tek tek ya da toplu olarak "
        "ekleyebilirsiniz."
    )
    pdf.blocks([
        ("h", "Senaryo A — Ürün grubu tanımlama"),
        ("step", "Üst menüden Kişiler (Contacts) uygulamasını açın."),
        ("step", "Sol menüden Müşteri Ürünleri → Ürün Grupları "
                  "(Product Groups) seçin."),
        ("step", "Yeni kayıt oluşturun; örneğin adını \"2026 Filosu\" "
                  "gibi bir isim verin."),
        ("step", "Ürünler alanından gruba dahil edilecek ürünleri ekleyin."),
        ("step", "Kaydedin."),
        ("note", "Ürün seçmeden grup oluşturursanız, grup tüm ürünler "
                  "için geçerli sayılır. Ürün listesinde yalnızca satışa "
                  "açık ürünler görünür."),

        ("h", "Senaryo B — Müşteriye tek tek ürün ekleme"),
        ("step", "Kişiler uygulamasından ilgili müşteriyi açın."),
        ("step", "Ürünler (Products) sekmesine gidin."),
        ("step", "Listenin alt satırına tıklayıp yeni satır ekleyin."),
        ("step", "Product alanından ürünü seçin; Group ve Not alanlarını "
                  "doldurun."),
        ("step", "Kaydedin. Satırları tutamaçtan sürükleyerek "
                  "sıralayabilirsiniz."),

        ("h", "Senaryo C — Toplu ürün ekleme"),
        ("step", "Müşteri kartında Ürünler sekmesi → \"Bulk Add Products\" "
                  "butonuna basın."),
        ("step", "Açılan pencerede önce Group, ardından Product Category "
                  "ve/veya Tags seçin; ürün listesi otomatik dolar."),
        ("step", "İstemediğiniz ürünleri listeden kaldırın."),
        ("step", "\"Add Products\" ile ekleyin."),
        ("note", "Müşteride zaten kayıtlı olan ürünler tekrar eklenmez."),

        ("h", "Senaryo D — Tüm müşteri-ürün kayıtlarını görüntüleme"),
        ("step", "Kişiler → Müşteri Ürünleri → Ürünler menüsünü açın."),
        ("step", "Arama çubuğundan müşteri, ürün veya grup bazında "
                  "filtreleyip gruplama yapabilirsiniz."),
        ("step", "Müşteri kartındaki Products sayaç butonu da o müşterinin "
                  "ürünlerini listeler."),
    ])
    return pdf


def doc_linked_companies():
    pdf = Guide("Bağlı Şirketler", "MTR Linked Companies")
    pdf.add_page()
    pdf.intro(
        "Bu modül, bir grup şirketi altında kendi ticari kimliğini koruyan "
        "bağımsız şirketler tanımlamanızı sağlar. Bağlı şirket kendi vergi "
        "numarasını, cari hesabını, ödeme koşulunu ve muhasebe kayıtlarını "
        "ayrı tutar; buna rağmen grup şirketinin sayaçları bağlı "
        "şirketlerin belgelerini de toplar."
    )
    pdf.blocks([
        ("p", "Önemli: \"Independent Company\" bayrağını yalnızca muhasebe "
              "yöneticisi yetkisine sahip kullanıcılar değiştirebilir ve "
              "bağlı şirketi gruplar arası taşıyabilir."),

        ("h", "Senaryo A — Yeni bağımsız şirket oluşturma"),
        ("step", "Kişiler → Yeni Kişi ile formu açın."),
        ("step", "Ad, adres ve iletişim bilgilerini girin."),
        ("step", "Parent Company alanına grup şirketini seçin."),
        ("step", "\"Independent Company\" kutusunu işaretleyin. Adres tipi "
                  "otomatik olarak \"Other\" olur; bu, şirketin kendi "
                  "adresini kullanmasını sağlar."),
        ("step", "Vergi numarası, ödeme koşulu ve cari hesap gibi şirket "
                  "bilgilerini doldurun."),
        ("step", "Kaydedin."),
        ("note", "Bayrak işaretlendiğinde şirket kendi ticari varlığı olur; "
                  "vergi no ve muhasebe ayarları grup şirketiyle "
                  "senkronize edilmez."),

        ("h", "Senaryo B — Mevcut firmayı bağımsız şirket yapma"),
        ("step", "Kişiler listesinden firmayı açın."),
        ("step", "Parent Company olarak grup şirketini atayın."),
        ("step", "\"Independent Company\" bayrağını işaretleyin ve kaydedin."),
        ("note", "Parent atanmış bir partnerda bayrak sonradan "
                  "kaldırılamaz; önce parent bağlantısını boşaltmanız "
                  "gerekir."),

        ("h", "Kurallar ve uyarılar"),
        ("bullet", "Bağımsız şirket mutlaka \"Other\" adres tipinde olmalıdır; "
                   "kişi (contact) tipi olamaz."),
        ("bullet", "Firma daha önce başka bir şirketin ticari varlığı altında "
                   "muhasebe kaydı oluşturduysa bağımsız şirket yapılamaz. "
                   "Bu durumda ayrı bir partner kartı açın."),
        ("bullet", "Yetkisiz kullanıcılar bayrağı değiştiremez veya "
                   "bağlı şirketi başka gruba taşıyamaz."),

        ("h", "Senaryo C — Bağlı şirketleri takip etme"),
        ("step", "Grup şirketi kartında \"Linked Companies\" ve \"Projects\" "
                  "akıllı butonları görünür."),
        ("step", "Linked Companies butonu bağlı şirketleri listeler; "
                  "\"New\" ile açılan formda parent ve bayrak otomatik "
                  "gelir."),
        ("step", "Kişiler arama filtresindeki \"Linked Companies\" filtresi "
                  "ile yalnızca bağımsız şirketleri listeleyebilirsiniz."),
        ("step", "Satış siparişleri ve faturaların arama ekranında "
                  "\"Group Company\" ile gruplama yapılarak grup bazında "
                  "konsolide raporlama yapılabilir."),
    ])
    return pdf


def doc_vessel_partner():
    pdf = Guide("Gemi Satış", "MTR Vessel Sales")
    pdf.add_page()
    pdf.intro(
        "Bu modül denizcilik satışlarında, yönetim şirketi adına tek bir "
        "Master Quotation (ana teklif) hazırlayıp her gemi için ayrı "
        "satış teklifi üretmenizi sağlar. Teklifler geminin yasal firmasına "
        "kesilir ve ana teklife tam izlenebilirlik sağlanır."
    )
    pdf.blocks([
        ("h", "Senaryo A — Gemi kartı oluşturma"),
        ("step", "Kişiler → Yeni Kişi ile formu açın."),
        ("step", "Gemi adını yazın ve \"Vessel\" kutusunu işaretleyin."),
        ("step", "IMO Number, Vessel Name, Flag (bayrak ülkesi) ve "
                  "Management Company alanlarını doldurun."),
        ("step", "Parent Company olarak geminin yasal/ticari firmasını "
                  "(armador veya yönetim şirketi) seçin; faturalar bu "
                  "firmaya kesilir."),
        ("step", "Management Company boş bırakılırsa parent otomatik "
                  "yönetim şirketi sayılır."),
        ("step", "Kaydedin."),
        ("note", "Aynı IMO numarasıyla ikinci bir gemi eklenirse uyarı "
                  "çıkar; yine de kaydedebilirsiniz. Gemi kartında Orders, "
                  "Projects ve Invoices sayaç butonları görünür."),

        ("h", "Senaryo B — Master Quotation oluşturma"),
        ("step", "Satış → Yeni Teklif açın; müşteri olarak yönetim/armador "
                  "şirketini seçin."),
        ("step", "\"Is Master Quotation\" kutusunu işaretleyin ve ürün "
                  "kalemlerini girin."),
        ("step", "Kaydedin."),
        ("note", "Master quotation onaylanamaz ve faturalanamaz; bu "
                  "normaldir. Asıl teklifler gemi bazında üretilir."),

        ("h", "Senaryo C — Gemi tekliflerini üretme"),
        ("step", "Master quotation üzerinde \"Create Vessel Quotations\" "
                  "butonuna basın."),
        ("step", "Vessels sekmesinde gemiler listelenir; yönetim şirketine "
                  "bağlı gemiler otomatik seçili gelir. İstediğiniz "
                  "seçimi değiştirebilirsiniz."),
        ("step", "Allocation sekmesinde her ürün satırının tutarı gemiler "
                  "arasında dağıtılır; sistem eşit pay önerir."),
        ("bullet", "Distribute Equally: seçili gemilere eşit böler."),
        ("bullet", "Full Amount to Each: her gemiye tam tutarı yazar "
                   "(toplam aşılır, fark uyarısı gösterilir)."),
        ("bullet", "Tutarları elle de düzenleyebilirsiniz."),
        ("step", "Sarı uyarı bandı, dağıtım toplamı teklif satırıyla "
                  "uyuşmadığında farkı gösterir."),
        ("step", "\"Create Quotations\" ile her seçili gemi için ayrı "
                  "teklif oluşur ve liste açılır."),

        ("h", "Senaryo D — Gemi teklifleriyle çalışma"),
        ("step", "Her teklifin Müşteri alanı geminin yasal firmasıdır; "
                  "Master Quotation ve Vessel alanları doludur."),
        ("step", "Teklifleri normal akışta onaylayıp faturalandırabilirsiniz; "
                  "fatura Vessel alanını kaynak siparişten alır."),
        ("step", "Onaylanan tekliften oluşan proje, Vessel alanını otomatik "
                  "devralır."),
        ("step", "Satış aramasında \"Master Quotations\" ve \"Vessel "
                  "Quotations\" filtreleri ile Master Quotation / Vessel "
                  "gruplamaları mevcuttur."),
        ("note", "Aynı master altında aynı gemi için ikinci teklif "
                  "oluşturulamaz. Master satırlarındaki Allocated / "
                  "Remaining sütunlarıyla dağıtım takibi yapılır. Master "
                  "quotation'lar satış raporuna dahil edilmez, çift sayım "
                  "olmaz."),
    ])
    return pdf


def doc_helpdesk_ticket_to_task():
    pdf = Guide("Destekten Görev", "Helpdesk Ticket to Task")
    pdf.add_page()
    pdf.intro(
        "Bu modül, destek talebinden (ticket) proje görevi oluşturmanızı "
        "sağlar. Standart dönüşüm aksiyonunun aksine talep arşivlenmez; "
        "iş görevde yürütülür, müşteri iletişimi talepte sürer."
    )
    pdf.blocks([
        ("h", "Senaryo A — Ticket'tan görev oluşturma"),
        ("step", "Yardım Masası uygulamasından ilgili ticket'ı açın."),
        ("step", "Üstteki \"Create Task\" butonuna basın (yalnızca proje "
                  "yetkisi olan kullanıcılar bu butonu görür)."),
        ("step", "Açılan pencerede başlık ve açıklama talep bilgileriyle "
                  "gelir; Project ve Assigned to alanlarını seçin."),
        ("step", "\"Create Task\" ile görevi oluşturun; görev formu açılır."),

        ("h", "Senaryo B — Takip ve geçiş"),
        ("step", "Ticket üzerindeki Tasks sayacı görev sayısını gösterir; "
                  "Tasks butonu görevlere götürür. Tek görev varsa doğrudan "
                  "görev formu açılır."),
        ("step", "Görev üzerindeki Ticket butonu sizi talebe geri götürür."),
        ("step", "Her iki kaydın sohbet geçmişine bağlantı notu "
                  "düşülür."),
        ("note", "Bir ticket için yalnızca bir görev oluşturulabilir; "
                  "görev zaten varsa buton görünmez."),
    ])
    return pdf


def doc_product_ticket_task():
    pdf = Guide("Ürün-Bilet-Görev Bağı", "Product Ticket & Task Link")
    pdf.add_page()
    pdf.intro(
        "Bu modül, destek taleplerini ve proje görevlerini ürünle "
        "ilişkilendirir; ürün bazında talep ve görev raporlaması yapmanızı "
        "sağlar."
    )
    pdf.blocks([
        ("h", "Senaryo A — Talebe ürün atama"),
        ("step", "Yardım Masası → ilgili ticket'ı açın."),
        ("step", "Müşteri alanının yanındaki Product alanından ürünü seçin "
                  "ve kaydedin."),
        ("step", "Ticket listesinde Product sütunu (kolon ayarlarından "
                  "açılabilir), aramada Product filtresi ve Product "
                  "gruplaması kullanılabilir."),

        ("h", "Senaryo B — Göreve ürün atama"),
        ("step", "Proje → Görevler'den görevi açın."),
        ("step", "Customer alanının yanındaki Product alanından ürünü "
                  "seçin ve kaydedin."),
        ("step", "Görev aramasında Product filtresi ve gruplaması; "
                  "listede Product sütunu mevcuttur."),

        ("h", "Senaryo C — Ürün kartından takip"),
        ("step", "Ürünler uygulamasından ürünü açın."),
        ("step", "Sağ üstteki Tickets ve Tasks sayaç butonlarına basarak "
                  "o ürüne bağlı talepleri ve görevleri listeleyin."),
        ("note", "Ticket'tan \"Create Task\" ile görev oluşturulursa "
                  "ürün otomatik olarak göreve de taşınır."),
    ])
    return pdf


def doc_project_task_partner():
    pdf = Guide("Görevde Çoklu İş Ortağı", "Project Task Partner")
    pdf.add_page()
    pdf.intro(
        "Bu modül, bir göreve tek bir müşteri yerine birden fazla iş "
        "ortağı eklemenizi sağlar."
    )
    pdf.blocks([
        ("h", "Senaryo A — Çoklu iş ortağı olan görev oluşturma"),
        ("step", "Proje → Görevler → Yeni ile formu açın."),
        ("step", "\"Multi Partner\" kutusunu işaretleyin; Customer alanı "
                  "gizlenir ve Partners sekmesi belirir."),
        ("step", "Partners alanına iş ortaklarını arayıp ekleyin."),
        ("step", "Kaydedin."),

        ("h", "Kurallar"),
        ("bullet", "Multi Partner işaretliyken Customer alanı kullanılmaz; "
                   "Partners sekmesi esas alınır."),
        ("bullet", "Multi Partner'ı işaretlediğinizde o an seçili Customer, "
                   "Partners listesine otomatik eklenir."),
        ("bullet", "Alt görev (sub-task) oluşturursanız üst görevin "
                   "partnerleri ve Multi Partner ayarı otomatik devralınır."),

        ("h", "Senaryo B — İş ortağı bazında görev takibi"),
        ("step", "Kişiler → ilgili iş ortağını açın."),
        ("step", "Tasks sayacı, ortak olduğu çoklu partner görevlerini de "
                  "sayarak gösterir."),
        ("step", "Tasks butonu ilgili görevleri listeler."),
    ])
    return pdf


def main():
    docs = [
        ("partner_products_kullanici_kilavuzu.pdf", doc_partner_products),
        ("mtr_linked_companies_kullanici_kilavuzu.pdf", doc_linked_companies),
        ("mtr_vessel_partner_kullanici_kilavuzu.pdf", doc_vessel_partner),
        ("helpdesk_ticket_to_task_kullanici_kilavuzu.pdf",
         doc_helpdesk_ticket_to_task),
        ("product_ticket_task_kullanici_kilavuzu.pdf", doc_product_ticket_task),
        ("project_task_partner_kullanici_kilavuzu.pdf", doc_project_task_partner),
    ]
    for filename, builder in docs:
        pdf = builder()
        path = os.path.join(OUT_DIR, filename)
        pdf.output(path)
        print("OK", path)


if __name__ == "__main__":
    main()
