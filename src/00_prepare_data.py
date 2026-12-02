"""Convert UCI Online Retail XLSX to CSV without changing the source workbook."""
import csv
import hashlib
import sys
from datetime import datetime, date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
from openpyxl import load_workbook

SOURCE = ROOT / 'data' / 'raw' / 'Online Retail.xlsx'
DEST = ROOT / 'data' / 'raw' / 'online_retail.csv'
EXPECTED_HEADER = ('InvoiceNo', 'StockCode', 'Description', 'Quantity',
                   'InvoiceDate', 'UnitPrice', 'CustomerID', 'Country')
EXPECTED_ROWS = 541909


def sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def convert_value(value):
    if isinstance(value, datetime):
        return value.isoformat(sep=' ', timespec='seconds')
    if isinstance(value, date):
        return value.isoformat()
    return '' if value is None else value


def main():
    if not SOURCE.is_file():
        raise FileNotFoundError(SOURCE)
    print('=== ONLINE RETAIL - DATA PREPARATION ===', flush=True)
    print('Source:', SOURCE, flush=True)
    print('Source bytes:', SOURCE.stat().st_size, flush=True)
    print('Source SHA-256:', sha256(SOURCE), flush=True)
    temp = DEST.with_suffix('.csv.tmp')
    workbook = load_workbook(SOURCE, read_only=True, data_only=True)
    try:
        sheet = workbook[workbook.sheetnames[0]]
        rows = sheet.iter_rows(values_only=True)
        header = tuple(next(rows))
        if header != EXPECTED_HEADER:
            raise ValueError(f'Unexpected header: {header!r}')
        print('Worksheet:', sheet.title, flush=True)
        print('Columns:', ', '.join(header), flush=True)
        count = 0
        with temp.open('w', encoding='utf-8', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(header)
            for row in rows:
                writer.writerow([convert_value(value) for value in row])
                count += 1
                if count % 100000 == 0:
                    print(f'Converted rows: {count:,}', flush=True)
        if count != EXPECTED_ROWS:
            raise ValueError(f'Expected {EXPECTED_ROWS} data rows; found {count}')
        with temp.open('r', encoding='utf-8', newline='') as f:
            reader = csv.reader(f)
            if tuple(next(reader)) != EXPECTED_HEADER:
                raise ValueError('CSV header verification failed')
            verified = 0
            for row in reader:
                if len(row) != len(EXPECTED_HEADER):
                    raise ValueError(f'Invalid CSV row width at record {verified + 1}')
                verified += 1
        if verified != count:
            raise ValueError('CSV record count verification failed')
        temp.replace(DEST)
        print('CSV:', DEST)
        print('Data records:', verified)
        print('Columns:', len(EXPECTED_HEADER))
        print('CSV bytes:', DEST.stat().st_size)
        print('CSV SHA-256:', sha256(DEST))
        print('PREPARE_DATA_RESULT=PASS')
    finally:
        workbook.close()
        if temp.exists():
            temp.unlink()


if __name__ == '__main__':
    main()
