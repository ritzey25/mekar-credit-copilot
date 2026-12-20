"""RIPLAY Umum checklists as slots, and what the extractor must read from each slot."""

INVOICE = [
    # slot, RIPLAY label, required[, "extra"]
    ("company_profile", "Company profile perusahaan", True),
    ("akta", "Akta pendirian dan perubahan beserta SK Menkumham", True),
    ("npwp", "NPWP perusahaan", True),
    ("nib", "NIB perusahaan", True),
    ("skdu", "SKDU perusahaan", True),
    ("ktp", "KTP dan NPWP Direksi dan Komisaris", True),
    ("invoice", "Invoice", True),
    ("mou", "MOU dengan buyer (jika ada)", False),
    ("financials_3m", "Laporan keuangan 3 bulan terakhir", True),
    ("financials_2y", "Laporan keuangan 2 tahun terakhir", True),
    ("bank_statement", "Rekening koran 6 bulan terakhir", True),
]

KOPERASI = [
    ("company_profile", "Company profile Koperasi", True),
    ("brochure", "Brosur produk Koperasi", True),
    ("akta_pendirian", "Akta pendirian Koperasi beserta pengesahan", True),
    ("akta_perubahan", "Akta perubahan Koperasi beserta pengesahan", True),
    ("adart", "AD/ART Koperasi beserta pengesahan", True),
    ("structure", "Susunan pengurus dan struktur organisasi", True),
    ("cv", "CV Pengawas, Pengurus, Direksi, Manajer", True),
    ("ktp", "KTP Pengawas, Pengurus, Direksi, Manajer", True),
    ("npwp", "NPWP Koperasi", True),
    ("nib", "NIB Koperasi", True),
    ("skdu", "SKDU Koperasi", True),
    ("sop_funding", "SOP penghimpunan dana", True),
    ("sop_lending", "SOP penyaluran kredit", True),
    # 4th field "extra": asked by Mekar credit beyond today's RIPLAY list, to judge financial health and a limit
    ("financials_koperasi", "Laporan keuangan 2 tahun (neraca dan SHU)", True, "extra"),
    ("loan_aging", "Kolektibilitas atau aging pinjaman anggota", True, "extra"),
    ("rat_report", "Berita acara RAT tahun buku terakhir", True, "extra"),
]

PRODUCTS = {"invoice": INVOICE, "koperasi": KOPERASI}

PERSONS = '"persons": [{"name": F, "role": F}]'
KTP = '"persons": [{"nik": F, "name": F, "birth": F (v = birth date as YYYY-MM-DD), "gender": F, "address": F, "role": F}]'

# What to read per slot. F means {"v": value, "p": page number, "q": exact text as printed}.
SCHEMA = {
    "company_profile": '{"entity_name": F, "address": F}',
    "brochure": "{}",
    "akta": '{"entity_name": F, "akta_number": F, "akta_date": F (v as YYYY-MM-DD), "sk_number": F, ' + PERSONS + "}",
    "akta_pendirian": '{"entity_name": F, "akta_number": F, "akta_date": F (v as YYYY-MM-DD), "approval_number": F}',
    "akta_perubahan": '{"entity_name": F, "akta_number": F, "akta_date": F (v as YYYY-MM-DD), "approval_number": F, ' + PERSONS + "}",
    "adart": '{"approval_number": F or null if there is no approval (pengesahan) page}',
    "structure": "{" + PERSONS + "}",
    "cv": "{" + PERSONS + "}",
    "ktp": "{" + KTP + "}",
    "npwp": '{"npwp": F (v digits only), "entity_name": F}',
    "nib": '{"nib": F (v digits only), "entity_name": F}',
    "skdu": '{"number": F, "entity_name": F, "valid_until": F (v as YYYY-MM-DD)}',
    "invoice": '{"seller_name": F, "buyer_name": F, "invoice_number": F, "invoice_date": F (v as YYYY-MM-DD), '
               '"due_date": F (v as YYYY-MM-DD), "total_amount": F (v as integer rupiah)}',
    "mou": '{"mou_number": F, "mou_date": F (v as YYYY-MM-DD), "party_seller": F, "party_buyer": F, '
           '"valid_until": F (v as YYYY-MM-DD), "max_invoice_amount": F (v as integer rupiah), "payment_term_days": F (v integer)}',
    "financials_3m": '{"revenue_by_month": {"YYYY-MM": F (v integer rupiah)}, "total_assets": F, "total_liabilities": F, "total_equity": F}',
    "financials_2y": '{"revenue_2024": F, "revenue_2025": F, "net_income_2025": F, "total_assets_2025": F, '
                     '"total_liabilities_2025": F, "total_equity_2025": F}  (all v as integer rupiah)',
    "bank_statement": '{"holder": F, "account": F, "opening_balance": F (v integer rupiah), "closing_balance": F (v integer rupiah)}',
    "financials_koperasi": '{"total_assets_2025": F, "member_loans_2025": F, "member_savings_2025": F, "total_liabilities_2025": F, '
                           '"total_equity_2025": F, "service_income_2025": F, "shu_2025": F, "shu_2024": F}  (all v as integer rupiah)',
    "loan_aging": '{"lancar": F, "dpk": F, "kurang_lancar": F, "diragukan": F, "macet": F, "total": F}  (all v as integer rupiah)',
    "rat_report": '{"book_year": F (v integer), "rat_date": F (v as YYYY-MM-DD), "attendance": F}',
    "sop_funding": '{"title": F}',
    "sop_lending": '{"title": F}',
}
