import streamlit as st
from PIL import Image
from fpdf import FPDF
import datetime
import pandas as pd

st.set_page_config(layout="wide")

# تحميل الشعار
logo = Image.open("Glanzwerk_logo_no_background.png")

# عرض الشعار والعنوان الرئيسي
col1, col2 = st.columns([1, 4])
with col1:
    st.image(logo, width=150)
with col2:
    st.title("نظام فواتير Glanzwerk Rheinland")

st.sidebar.header("إعدادات الفاتورة")

# بيانات العميل
customer_name = st.sidebar.text_input("اسم العميل", "")
car_license = st.sidebar.text_input("رقم لوحة السيارة", "")
invoice_date = st.sidebar.date_input("تاريخ الفاتورة", datetime.date.today())

# قائمة الخدمات الافتراضية
default_services = {
    "Außenreinigung per Hand": 70.00,
    "Felgenreinigung & Flugrostentfernung": 30.00,
    "Innenraumreinigung": 50.00,
    "Lederreinigung & -pflege": 80.00,
    "Lederreparatur": 150.00,
    "Polster- & Teppichreinigung": 100.00,
    "Scheibenreinigung innen & außen": 20.00,
    "Lackpolitur & Glanzversiegelung": 200.00,
    "Nano-Keramik-Versiegelung": 300.00,
    "Motorraumreinigung": 40.00,
    "Geruchsneutralisierung & Ozonbehandlung": 60.00,
    "Tierhaarentfernung": 50.00,
    "Hagelschaden- und Dellenentfernung": 250.00,
    "Auto Folieren": 500.00,
    "Abhol- und Bringservice": 25.00,
}

# إدارة الخدمات في الفاتورة
st.subheader("الخدمات")

if 'services_data' not in st.session_state:
    st.session_state.services_data = pd.DataFrame(
        columns=["الوصف", "الكمية", "سعر الوحدة", "الإجمالي", "MwSt", "الإجمالي مع MwSt"]
    )

service_description = st.selectbox("اختر خدمة", list(default_services.keys()) + ["أخرى (إدخال يدوي)"])
if service_description == "أخرى (إدخال يدوي)":
    custom_description = st.text_input("وصف الخدمة المخصصة")
    unit_price = st.number_input("سعر الوحدة للخدمة المخصصة", min_value=0.0, format="%.2f")
    description_to_add = custom_description
else:
    unit_price = default_services[service_description]
    description_to_add = service_description

quantity = st.number_input("الكمية", min_value=1, value=1)

if st.button("إضافة خدمة"):    
    total_before_vat = quantity * unit_price
    vat_amount = total_before_vat * 0.19
    total_with_vat = total_before_vat + vat_amount

    new_service = pd.DataFrame([{
        "الوصف": description_to_add,
        "الكمية": quantity,
        "سعر الوحدة": f"{unit_price:.2f}€",
        "الإجمالي": f"{total_before_vat:.2f}€",
        "MwSt": f"{vat_amount:.2f}€",
        "الإجمالي مع MwSt": f"{total_with_vat:.2f}€"
    }])
    st.session_state.services_data = pd.concat([st.session_state.services_data, new_service], ignore_index=True)

st.dataframe(st.session_state.services_data, use_container_width=True)

# ملخص الفاتورة
st.subheader("ملخص الفاتورة")

subtotal = sum(float(item.replace('€', '')) for item in st.session_state.services_data["الإجمالي"])
vat_total = sum(float(item.replace('€', '')) for item in st.session_state.services_data["MwSt"])

discount_type = st.radio("نوع الخصم", ("لا يوجد", "نسبة مئوية", "مبلغ ثابت"))
discount_amount = 0.0
if discount_type == "نسبة مئوية":
    discount_percentage = st.slider("نسبة الخصم (%) ", 0, 100, 0)
    discount_amount = subtotal * (discount_percentage / 100)
elif discount_type == "مبلغ ثابت":
    discount_amount = st.number_input("مبلغ الخصم الثابت", min_value=0.0, format="%.2f")

final_subtotal = subtotal - discount_amount
final_vat_total = final_subtotal * 0.19 # VAT is applied after discount
final_total = final_subtotal + final_vat_total

st.write(f"الإجمالي الفرعي: {subtotal:.2f}€")
st.write(f"الخصم: {discount_amount:.2f}€")
st.write(f"الإجمالي بعد الخصم: {final_subtotal:.2f}€")
st.write(f"ضريبة القيمة المضافة (19%): {final_vat_total:.2f}€")
st.write(f"الإجمالي الكلي: {final_total:.2f}€")

# طريقة الدفع
payment_method = st.selectbox("طريقة الدفع", ("نقداً", "بطاقة", "تحويل بنكي", "PayPal"))

# إنشاء PDF
class PDF(FPDF):
    def header(self):
        self.image("Glanzwerk_logo_no_background.png", 10, 8, 33)
        self.set_font('Arial', 'B', 10)
        self.cell(0, 5, 'Glanzwerk Rheinland', 0, 1, 'R')
        self.cell(0, 5, 'Krasnaer Str. 1', 0, 1, 'R')
        self.cell(0, 5, '56566 Neuwied', 0, 1, 'R')
        self.cell(0, 5, 'Deutschland', 0, 1, 'R')
        self.ln(20)

    def footer(self):
        self.set_y(-15)
        self.set_font('Arial', 'I', 8)
        self.cell(0, 10, f'Page {self.page_no()}/{{nb}}', 0, 0, 'C')

def create_invoice_pdf(customer_name, car_license, invoice_date, services_data, subtotal, discount_amount, final_subtotal, final_vat_total, final_total, payment_method):
    pdf = PDF()
    pdf.add_page()
    pdf.set_font('Arial', '', 12)

    # معلومات العميل والفاتورة
    pdf.cell(0, 10, f'اسم العميل: {customer_name}', 0, 1)
    pdf.cell(0, 10, f'رقم لوحة السيارة: {car_license}', 0, 1)
    pdf.cell(0, 10, f'تاريخ الفاتورة: {invoice_date.strftime("%d.%m.%Y")}', 0, 1)
    pdf.ln(10)

    # جدول الخدمات
    pdf.set_font('Arial', 'B', 10)
    pdf.cell(70, 10, 'الوصف', 1)
    pdf.cell(20, 10, 'الكمية', 1)
    pdf.cell(30, 10, 'سعر الوحدة', 1)
    pdf.cell(30, 10, 'الإجمالي', 1)
    pdf.cell(20, 10, 'MwSt', 1)
    pdf.cell(30, 10, 'الإجمالي مع MwSt', 1)
    pdf.ln()

    pdf.set_font('Arial', '', 10)
    for index, row in services_data.iterrows():
        pdf.cell(70, 10, row["الوصف"], 1)
        pdf.cell(20, 10, str(row["الكمية"]), 1)
        pdf.cell(30, 10, row["سعر الوحدة"], 1)
        pdf.cell(30, 10, row["الإجمالي"], 1)
        pdf.cell(20, 10, row["MwSt"], 1)
        pdf.cell(30, 10, row["الإجمالي مع MwSt"], 1)
        pdf.ln()

    pdf.ln(10)

    # ملخص الفاتورة
    pdf.set_font('Arial', 'B', 12)
    pdf.cell(0, 10, f'الإجمالي الفرعي: {subtotal:.2f}€', 0, 1, 'R')
    pdf.cell(0, 10, f'الخصم: {discount_amount:.2f}€', 0, 1, 'R')
    pdf.cell(0, 10, f'الإجمالي بعد الخصم: {final_subtotal:.2f}€', 0, 1, 'R')
    pdf.cell(0, 10, f'ضريبة القيمة المضافة (19%): {final_vat_total:.2f}€', 0, 1, 'R')
    pdf.cell(0, 10, f'الإجمالي الكلي: {final_total:.2f}€', 0, 1, 'R')
    pdf.ln(10)

    pdf.set_font('Arial', '', 12)
    pdf.cell(0, 10, f'طريقة الدفع: {payment_method}', 0, 1)

    invoice_filename = f"Rechnung_{customer_name.replace(' ', '_')}_{invoice_date.strftime('%Y-%m-%d')}.pdf"
    pdf.output(invoice_filename)
    return invoice_filename

if st.button("إنشاء فاتورة PDF"):    
    if customer_name and car_license and not st.session_state.services_data.empty:
        pdf_file = create_invoice_pdf(customer_name, car_license, invoice_date, st.session_state.services_data, subtotal, discount_amount, final_subtotal, final_vat_total, final_total, payment_method)
        with open(pdf_file, "rb") as f:
            st.download_button(
                label="تنزيل فاتورة PDF",
                data=f.read(),
                file_name=pdf_file,
                mime="application/pdf"
            )
        st.success("تم إنشاء فاتورة PDF بنجاح!")
    else:
        st.error("الرجاء إدخال اسم العميل ورقم لوحة السيارة وإضافة الخدمات.")


