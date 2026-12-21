
from io import BytesIO

from fastapi import HTTPException
from openpyxl import load_workbook

from app.modules.products.bulk_upload.bulk_template import (
    PRODUCT_COLUMNS,
    VARIANT_COLUMNS,
    KEYWORD_COLUMNS
)


def read_bulk_workbook(file_content: bytes):
    """
    Read and validate the Product Bulk Upload Excel workbook.

    Required worksheets:
        1. Products
        2. Variants
        3. Keywords

    Returns:
        {
            "products": [
                {
                    "row_number": 2,
                    "data": {...}
                }
            ],
            "variants": [
                {
                    "row_number": 2,
                    "data": {...}
                }
            ],
            "keywords": [
                {
                    "row_number": 2,
                    "data": {...}
                }
            ]
        }
    """

    try:
        workbook = load_workbook(
            filename=BytesIO(file_content),
            read_only=True,
            data_only=True
        )

    except Exception:
        raise HTTPException(
            status_code=400,
            detail=(
                "Invalid Excel file. "
                "Please upload a valid .xlsx workbook."
            )
        )

    try:
        # Validate required worksheets.
        required_sheets = [
            "Products",
            "Variants",
            "Keywords"
        ]

        for sheet_name in required_sheets:
            if sheet_name not in workbook.sheetnames:
                raise HTTPException(
                    status_code=400,
                    detail=f"Missing required worksheet: {sheet_name}"
                )

        # Get worksheets.
        products_ws = workbook["Products"]
        variants_ws = workbook["Variants"]
        keywords_ws = workbook["Keywords"]

        # Validate worksheet headers.
        validate_headers(
            products_ws,
            PRODUCT_COLUMNS,
            "Products"
        )

        validate_headers(
            variants_ws,
            VARIANT_COLUMNS,
            "Variants"
        )

        validate_headers(
            keywords_ws,
            KEYWORD_COLUMNS,
            "Keywords"
        )

        # Read worksheet data.
        products = read_sheet_rows(
            products_ws,
            PRODUCT_COLUMNS
        )

        variants = read_sheet_rows(
            variants_ws,
            VARIANT_COLUMNS
        )

        keywords = read_sheet_rows(
            keywords_ws,
            KEYWORD_COLUMNS
        )

        return {
            "products": products,
            "variants": variants,
            "keywords": keywords
        }

    finally:
        workbook.close()


def validate_headers(ws, expected_columns, sheet_name):
    """
    Validate worksheet column names and order.
    Extra non-empty columns are not allowed.
    Trailing empty Excel columns are ignored.
    """

    actual_columns = [
        cell.value
        for cell in next(
            ws.iter_rows(
                min_row=1,
                max_row=1
            )
        )
    ]

    # Remove trailing empty header cells.
    while actual_columns and actual_columns[-1] is None:
        actual_columns.pop()

    if actual_columns != expected_columns:
        raise HTTPException(
            status_code=400,
            detail={
                "message": (
                    f"Invalid headers in {sheet_name} worksheet."
                ),
                "expected": expected_columns,
                "received": actual_columns
            }
        )


def read_sheet_rows(ws, columns):
    """
    Read worksheet rows and preserve original Excel row numbers.
    Completely empty rows are ignored.
    Rejects unexpected data beyond the defined template columns.
    """

    rows = []

    for row_number, values in enumerate(
        ws.iter_rows(
            min_row=2,
            values_only=True
        ),
        start=2
    ):

        # Reject unexpected values beyond template columns.
        extra_values = values[len(columns):]

        if any(
            value is not None and str(value).strip() != ""
            for value in extra_values
        ):
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Unexpected data found beyond the defined "
                    f"columns in row {row_number}."
                )
            )

        data = {
            column: value
            for column, value in zip(columns, values)
        }

        # Ignore completely empty rows.
        if all(
            value is None or str(value).strip() == ""
            for value in data.values()
        ):
            continue

        rows.append({
            "row_number": row_number,
            "data": data
        })

    return rows
