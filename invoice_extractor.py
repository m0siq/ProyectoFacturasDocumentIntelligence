"""
Invoice Data Extraction & SQL Upload System
============================================
Automates extraction of energy invoice data from PDFs using Azure Document Intelligence
and uploads the data to SQL Server databases (local SQLEXPRESS or remote Azure SQL).

Author: Oscar Carrasquilla
Date: 2026-02-12
"""

import os
import re
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any

from azure.ai.formrecognizer import DocumentAnalysisClient
from azure.core.credentials import AzureKeyCredential
import pyodbc


# ============================================================================
# CONFIGURATION SECTION
# ============================================================================

# Azure Document Intelligence Configuration
# TODO: Replace these placeholders with your actual Azure credentials
AZURE_ENDPOINT = "https://TU-RECURSO.cognitiveservices.azure.com/"
AZURE_KEY = "TU_KEY_AQUI"

# Database Mode: True = Local SQLEXPRESS, False = Remote Azure SQL (Tajamar)
MODO_LOCAL = True

# Local Database Configuration (Windows Authentication)
LOCAL_SERVER = r"localhost\SQLEXPRESS"
LOCAL_DATABASE = "facturas"

# Remote Database Configuration (Tajamar Server)
REMOTE_SERVER = "3431tajamarserver.database.windows.net"
REMOTE_DATABASE = "facturas"
REMOTE_USER = "adm_alumno"
REMOTE_PASSWORD = "Tajamar3431_"

# Fixed Configuration Values
CORREO_ALUMNO = "oscar.carrasquilla@ejemplo.com"

# Invoice Source Folder
INVOICE_FOLDER = "./18_Factor"


# ============================================================================
# DATABASE CONNECTION FUNCTIONS
# ============================================================================

def get_database_connection():
    """
    Establishes a connection to the SQL Server database based on MODO_LOCAL flag.
    
    Returns:
        pyodbc.Connection: Active database connection
        
    Raises:
        Exception: If connection fails (handled by caller)
    """
    if MODO_LOCAL:
        # Local SQLEXPRESS with Windows Authentication (Trusted Connection)
        connection_string = (
            f"DRIVER={{ODBC Driver 17 for SQL Server}};"
            f"SERVER={LOCAL_SERVER};"
            f"DATABASE={LOCAL_DATABASE};"
            f"Trusted_Connection=yes;"
        )
        print(f"🔌 Connecting to LOCAL database: {LOCAL_SERVER}\\{LOCAL_DATABASE}")
    else:
        # Remote Azure SQL Server with SQL Authentication
        connection_string = (
            f"DRIVER={{ODBC Driver 17 for SQL Server}};"
            f"SERVER={REMOTE_SERVER};"
            f"DATABASE={REMOTE_DATABASE};"
            f"UID={REMOTE_USER};"
            f"PWD={REMOTE_PASSWORD};"
        )
        print(f"🔌 Connecting to REMOTE database: {REMOTE_SERVER}\\{REMOTE_DATABASE}")
    
    connection = pyodbc.connect(connection_string)
    print("✅ Database connection established successfully\n")
    return connection


# ============================================================================
# AZURE DOCUMENT INTELLIGENCE FUNCTIONS
# ============================================================================

def initialize_azure_client():
    """
    Initializes the Azure Document Analysis Client with credentials.
    
    Returns:
        DocumentAnalysisClient: Configured Azure client
    """
    if AZURE_ENDPOINT == "YOUR_ENDPOINT_HERE" or AZURE_KEY == "YOUR_KEY_HERE":
        raise ValueError(
            "⚠️  Azure credentials not configured! "
            "Please replace AZURE_ENDPOINT and AZURE_KEY with your actual credentials."
        )
    
    client = DocumentAnalysisClient(
        endpoint=AZURE_ENDPOINT,
        credential=AzureKeyCredential(AZURE_KEY)
    )
    print("✅ Azure Document Intelligence client initialized\n")
    return client


def extract_cups_fallback(text: str) -> Optional[str]:
    """
    Fallback function to extract CUPS identifier from invoice text.
    CUPS typically starts with 'ES' followed by 16-20 digits.
    
    Args:
        text (str): Full text content of the invoice
        
    Returns:
        str: CUPS identifier if found, None otherwise
    """
    # Pattern for Spanish CUPS: ES + 16-20 digits
    cups_pattern = r'ES\d{16,20}'
    match = re.search(cups_pattern, text, re.IGNORECASE)
    
    if match:
        cups = match.group(0).upper()
        print(f"   💡 CUPS extracted via fallback: {cups}")
        return cups
    
    return None


def extract_invoice_data(client: DocumentAnalysisClient, pdf_path: str) -> Dict[str, Any]:
    """
    Extracts invoice data from a PDF file using Azure Document Intelligence.
    
    Args:
        client: Azure DocumentAnalysisClient instance
        pdf_path: Path to the PDF invoice file
        
    Returns:
        dict: Extracted invoice data mapped to SQL schema columns
    """
    filename = os.path.basename(pdf_path)
    print(f"📄 Processing: {filename}")
    
    # Read PDF file
    with open(pdf_path, "rb") as pdf_file:
        poller = client.begin_analyze_document(
            "prebuilt-invoice",  # Azure's prebuilt invoice model
            document=pdf_file
        )
        result = poller.result()
    
    # Initialize data dictionary with default values
    invoice_data = {
        "CorreoAlumno": CORREO_ALUMNO,
        "Nombrefichero": filename,
        "NumFactura": None,
        "FechaFactura": None,
        "Cliente": None,
        "NIF_cliente": None,
        "Comercializadora": None,
        "NIF_comercializadora": None,
        "Direccion_cliente": None,
        "Poblacion_cliente": None,
        "Provincia_cliente": None,
        "CP_cliente": None,
        "Base_imponible": None,
        "CUPS": None,
    }
    
    # Extract data from the first document (assuming one invoice per PDF)
    if result.documents:
        document = result.documents[0]
        fields = document.fields
        
        # Extract Invoice Number
        if "InvoiceId" in fields and fields["InvoiceId"].value:
            invoice_data["NumFactura"] = str(fields["InvoiceId"].value)
            print(f"   ✓ Invoice Number: {invoice_data['NumFactura']}")
        
        # Extract Invoice Date and convert to datetime
        if "InvoiceDate" in fields and fields["InvoiceDate"].value:
            date_value = fields["InvoiceDate"].value
            if isinstance(date_value, str):
                # Try to parse various date formats
                try:
                    invoice_data["FechaFactura"] = datetime.strptime(date_value, "%Y-%m-%d")
                except ValueError:
                    try:
                        invoice_data["FechaFactura"] = datetime.strptime(date_value, "%d/%m/%Y")
                    except ValueError:
                        invoice_data["FechaFactura"] = None
            else:
                invoice_data["FechaFactura"] = date_value
            
            if invoice_data["FechaFactura"]:
                print(f"   ✓ Invoice Date: {invoice_data['FechaFactura'].strftime('%Y-%m-%d')}")
        
        # Extract Customer Name
        if "CustomerName" in fields and fields["CustomerName"].value:
            invoice_data["Cliente"] = str(fields["CustomerName"].value)
            print(f"   ✓ Customer Name: {invoice_data['Cliente']}")
        
        # Extract Customer Tax ID / NIF
        if "CustomerTaxId" in fields and fields["CustomerTaxId"].value:
            invoice_data["NIF_cliente"] = str(fields["CustomerTaxId"].value)
            print(f"   ✓ Customer NIF: {invoice_data['NIF_cliente']}")
        
        # Extract Vendor/Supplier Name (Comercializadora)
        if "VendorName" in fields and fields["VendorName"].value:
            invoice_data["Comercializadora"] = str(fields["VendorName"].value)
            print(f"   ✓ Vendor Name: {invoice_data['Comercializadora']}")
        
        # Extract Vendor Tax ID / NIF
        if "VendorTaxId" in fields and fields["VendorTaxId"].value:
            invoice_data["NIF_comercializadora"] = str(fields["VendorTaxId"].value)
            print(f"   ✓ Vendor NIF: {invoice_data['NIF_comercializadora']}")
        
        # Extract Customer Address
        if "CustomerAddress" in fields and fields["CustomerAddress"].value:
            address = fields["CustomerAddress"].value
            if hasattr(address, 'house_number') or hasattr(address, 'road'):
                # Address is structured
                address_parts = []
                if hasattr(address, 'road') and address.road:
                    address_parts.append(address.road)
                if hasattr(address, 'house_number') and address.house_number:
                    address_parts.append(address.house_number)
                invoice_data["Direccion_cliente"] = " ".join(address_parts) if address_parts else str(address)
                
                # Extract locality/city
                if hasattr(address, 'city') and address.city:
                    invoice_data["Poblacion_cliente"] = address.city
                
                # Extract state/province
                if hasattr(address, 'state') and address.state:
                    invoice_data["Provincia_cliente"] = address.state
                
                # Extract postal code
                if hasattr(address, 'postal_code') and address.postal_code:
                    invoice_data["CP_cliente"] = address.postal_code
            else:
                invoice_data["Direccion_cliente"] = str(address)
            
            print(f"   ✓ Customer Address: {invoice_data['Direccion_cliente']}")
        
        # Extract Subtotal / Base Imponible
        if "SubTotal" in fields and fields["SubTotal"].value:
            subtotal = fields["SubTotal"].value
            if hasattr(subtotal, 'amount'):
                invoice_data["Base_imponible"] = float(subtotal.amount)
            else:
                invoice_data["Base_imponible"] = float(subtotal)
            print(f"   ✓ Subtotal: {invoice_data['Base_imponible']}")
        
        # Extract CUPS (Utility Point Identifier)
        # First try from ServiceAddress or custom fields
        cups_found = False
        
        if "ServiceAddress" in fields and fields["ServiceAddress"].value:
            service_address = str(fields["ServiceAddress"].value)
            cups = extract_cups_fallback(service_address)
            if cups:
                invoice_data["CUPS"] = cups
                cups_found = True
        
        # If CUPS not found, search in the entire document content
        if not cups_found and result.content:
            cups = extract_cups_fallback(result.content)
            if cups:
                invoice_data["CUPS"] = cups
                cups_found = True
        
        if cups_found:
            print(f"   ✓ CUPS: {invoice_data['CUPS']}")
        else:
            print(f"   ⚠️  CUPS not found in document")
    
    print()  # Empty line for readability
    return invoice_data


# ============================================================================
# SQL DATABASE FUNCTIONS
# ============================================================================

def insert_invoice_to_database(connection: pyodbc.Connection, invoice_data: Dict[str, Any]) -> bool:
    """
    Inserts invoice data into the SQL Server database.
    
    Args:
        connection: Active database connection
        invoice_data: Dictionary containing extracted invoice data
        
    Returns:
        bool: True if insertion successful, False otherwise
    """
    cursor = connection.cursor()
    
    try:
        # Prepare INSERT statement with parameterized query (SQL injection protection)
        # Note: Column name has intentional typo "Diercción" to match existing schema
        insert_query = """
        INSERT INTO [dbo].[Factura] (
            [CorreoAlumno],
            [Nombrefichero],
            [NumFactura],
            [FechaFactura],
            [Cliente],
            [NIF cliente],
            [Comercializadora],
            [NIF comercializadora],
            [Diercción cliente],
            [Población cliente],
            [Provincia cliente],
            [CP cliente],
            [Base imponible],
            [CUPS]
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        
        # Execute INSERT with extracted data
        cursor.execute(insert_query, (
            invoice_data["CorreoAlumno"],
            invoice_data["Nombrefichero"],
            invoice_data["NumFactura"],
            invoice_data["FechaFactura"],
            invoice_data["Cliente"],
            invoice_data["NIF_cliente"],
            invoice_data["Comercializadora"],
            invoice_data["NIF_comercializadora"],
            invoice_data["Direccion_cliente"],
            invoice_data["Poblacion_cliente"],
            invoice_data["Provincia_cliente"],
            invoice_data["CP_cliente"],
            invoice_data["Base_imponible"],
            invoice_data["CUPS"]
        ))
        
        connection.commit()
        print(f"✅ Successfully inserted: {invoice_data['Nombrefichero']}\n")
        return True
        
    except Exception as e:
        connection.rollback()
        print(f"❌ Error inserting {invoice_data['Nombrefichero']}: {str(e)}\n")
        return False


def print_invoice_to_console(invoice_data: Dict[str, Any]):
    """
    Prints invoice data to console as a fallback when database is unavailable.
    
    Args:
        invoice_data: Dictionary containing extracted invoice data
    """
    print("=" * 80)
    print("EXTRACTED INVOICE DATA (Database unavailable - printing to console)")
    print("=" * 80)
    print(f"Filename:          {invoice_data['Nombrefichero']}")
    print(f"Email:             {invoice_data['CorreoAlumno']}")
    print(f"Invoice Number:    {invoice_data['NumFactura']}")
    print(f"Invoice Date:      {invoice_data['FechaFactura']}")
    print(f"Customer Name:     {invoice_data['Cliente']}")
    print(f"Customer NIF:      {invoice_data['NIF_cliente']}")
    print(f"Vendor:            {invoice_data['Comercializadora']}")
    print(f"Vendor NIF:        {invoice_data['NIF_comercializadora']}")
    print(f"Address:           {invoice_data['Direccion_cliente']}")
    print(f"City:              {invoice_data['Poblacion_cliente']}")
    print(f"Province:          {invoice_data['Provincia_cliente']}")
    print(f"Postal Code:       {invoice_data['CP_cliente']}")
    print(f"Subtotal:          {invoice_data['Base_imponible']}")
    print(f"CUPS:              {invoice_data['CUPS']}")
    print("=" * 80)
    print()


# ============================================================================
# MAIN EXECUTION
# ============================================================================

def main():
    """
    Main execution function: processes all PDFs in the invoice folder and
    uploads extracted data to SQL Server database.
    """
    print("=" * 80)
    print("INVOICE DATA EXTRACTION & SQL UPLOAD SYSTEM")
    print("=" * 80)
    print()
    
    # Initialize Azure Document Intelligence client
    try:
        azure_client = initialize_azure_client()
    except Exception as e:
        print(f"❌ Failed to initialize Azure client: {str(e)}")
        return
    
    # Try to establish database connection
    db_connection = None
    use_database = True
    
    try:
        db_connection = get_database_connection()
    except Exception as e:
        print(f"⚠️  Database connection failed: {str(e)}")
        print("⚠️  Will print extracted data to console instead\n")
        use_database = False
    
    # Get all PDF files from the invoice folder
    invoice_folder_path = Path(INVOICE_FOLDER)
    
    if not invoice_folder_path.exists():
        print(f"❌ Invoice folder not found: {INVOICE_FOLDER}")
        return
    
    pdf_files = list(invoice_folder_path.glob("*.pdf"))
    
    if not pdf_files:
        print(f"⚠️  No PDF files found in {INVOICE_FOLDER}")
        return
    
    print(f"📁 Found {len(pdf_files)} PDF file(s) to process\n")
    print("-" * 80)
    print()
    
    # Process each PDF invoice
    success_count = 0
    error_count = 0
    skipped_count = 0
    
    # Azure Document Intelligence file size limit (500 MB for general, 4 MB for free tier)
    MAX_FILE_SIZE_MB = 50  # Conservative limit to avoid issues
    
    for pdf_file in pdf_files:
        try:
            # Check file size before processing
            file_size_mb = pdf_file.stat().st_size / (1024 * 1024)
            
            if file_size_mb > MAX_FILE_SIZE_MB:
                print(f"⚠️  Skipping {pdf_file.name}: File too large ({file_size_mb:.2f} MB, max: {MAX_FILE_SIZE_MB} MB)")
                print(f"   💡 Tip: Compress the PDF or reduce image quality to process this file\n")
                skipped_count += 1
                continue
            
            # Extract data from PDF using Azure Document Intelligence
            invoice_data = extract_invoice_data(azure_client, str(pdf_file))
            
            if use_database and db_connection:
                # Insert into database
                if insert_invoice_to_database(db_connection, invoice_data):
                    success_count += 1
                else:
                    error_count += 1
            else:
                # Print to console as fallback
                print_invoice_to_console(invoice_data)
                success_count += 1
                
        except Exception as e:
            print(f"❌ Error processing {pdf_file.name}: {str(e)}\n")
            error_count += 1
    
    # Close database connection if open
    if db_connection:
        db_connection.close()
        print("🔌 Database connection closed")
    
    # Print summary
    print()
    print("=" * 80)
    print("PROCESSING SUMMARY")
    print("=" * 80)
    print(f"Total PDFs:        {len(pdf_files)}")
    print(f"Successful:        {success_count}")
    print(f"Errors:            {error_count}")
    print(f"Skipped (too large): {skipped_count}")
    print("=" * 80)


if __name__ == "__main__":
    main()
