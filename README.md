# Invoice Data Extraction & SQL Upload System

Automated system for extracting energy invoice data from PDFs using Azure Document Intelligence and uploading to SQL Server databases.

## 📋 Overview

This Python application automates the process of:
1. Reading energy invoice PDFs from a specified folder
2. Extracting key invoice data using Azure's AI-powered Document Intelligence service
3. Uploading the extracted data to a SQL Server database (local or remote)
4. Handling errors gracefully with fallback to console output

## 🎯 Features

- ✅ **Azure Document Intelligence Integration**: Uses prebuilt invoice model for accurate data extraction
- ✅ **Dual Database Connectivity**: Supports both local SQL Server Express and remote Azure SQL databases
- ✅ **CUPS Fallback Logic**: Smart extraction of Spanish utility point identifiers (CUPS) with regex fallback
- ✅ **Robust Error Handling**: Gracefully handles connection failures and processing errors
- ✅ **Batch Processing**: Processes multiple PDFs in one execution
- ✅ **Clean Code**: Well-documented, GitHub-ready code with detailed comments

## 🔧 Prerequisites

### Software Requirements
- **Python 3.8+**
- **Microsoft SQL Server** (SQL Server Express or Azure SQL Database)
- **ODBC Driver 17 for SQL Server** (or newer)

### Azure Requirements
- **Azure subscription** with Document Intelligence resource
- **Document Intelligence Endpoint** and **API Key**

### Database Requirements
The SQL Server database must have the `[dbo].[Factura]` table already created. See [Database Schema](#-database-schema) section below.

## 📦 Installation

### 1. Clone or Download the Project

```bash
git clone <your-repository-url>
cd proyecto34
```

### 2. Install Python Dependencies

```bash
pip install -r requirements.txt
```

The required packages are:
- `azure-ai-formrecognizer==3.3.2` - Azure Document Intelligence SDK
- `pyodbc==5.0.1` - SQL Server connectivity

### 3. Install ODBC Driver (if not already installed)

**Windows:**
Download and install [ODBC Driver 17 for SQL Server](https://learn.microsoft.com/en-us/sql/connect/odbc/download-odbc-driver-for-sql-server)

**Linux/Mac:**
Follow Microsoft's installation guide for your OS

## ⚙️ Configuration

### 1. Azure Document Intelligence Credentials

Open `invoice_extractor.py` and replace the placeholders with your actual credentials:

```python
AZURE_ENDPOINT = "https://your-resource-name.cognitiveservices.azure.com/"
AZURE_KEY = "your-azure-api-key-here"
```

**How to find your credentials:**
1. Go to [Azure Portal](https://portal.azure.com)
2. Navigate to your Document Intelligence resource
3. Go to "Keys and Endpoint"
4. Copy `Endpoint` and `Key 1`

### 2. Database Mode Selection

Choose between local and remote database by setting the `MODO_LOCAL` flag:

```python
# For local SQL Server Express
MODO_LOCAL = True

# For remote Azure SQL Server (Tajamar)
MODO_LOCAL = False
```

### 3. Email Configuration

Update the fixed email value if needed:

```python
CORREO_ALUMNO = "oscar.carrasquilla@ejemplo.com"
```

### 4. Invoice Folder

Ensure your PDF invoices are in the correct folder (default: `./18_Factor`). You can change this path if needed:

```python
INVOICE_FOLDER = "./18_Factor"
```

## 🚀 Usage

### Basic Execution

Simply run the script:

```bash
python invoice_extractor.py
```

### Expected Output

```
================================================================================
INVOICE DATA EXTRACTION & SQL UPLOAD SYSTEM
================================================================================

✅ Azure Document Intelligence client initialized

🔌 Connecting to LOCAL database: localhost\SQLEXPRESS\facturas
✅ Database connection established successfully

📁 Found 3 PDF file(s) to process

--------------------------------------------------------------------------------

📄 Processing: Factura_2024_001.pdf
   ✓ Invoice Number: FAC-2024-001
   ✓ Invoice Date: 2024-01-15
   ✓ Customer Name: Juan Pérez García
   ✓ Customer NIF: 12345678A
   ✓ Vendor Name: Factor Energia
   ✓ Vendor NIF: B12345678
   ✓ Customer Address: Calle Mayor 123
   ✓ Subtotal: 85.50
   💡 CUPS extracted via fallback: ES0031234567890123AB

✅ Successfully inserted: Factura_2024_001.pdf

[... more files ...]

================================================================================
PROCESSING SUMMARY
================================================================================
Total PDFs:        3
Successful:        3
Errors:            0
================================================================================
```

## 🗄️ Database Schema

The script expects the `[dbo].[Factura]` table with the following structure:

### Key Columns Populated by Script

| Column Name | Data Type | Description |
|------------|-----------|-------------|
| `CorreoAlumno` | varchar(100) | Student email (fixed value) |
| `Nombrefichero` | varchar(100) | PDF filename |
| `NumFactura` | varchar(50) | Invoice number/ID |
| `FechaFactura` | smalldatetime | Invoice date |
| `Cliente` | varchar(max) | Customer name |
| `[NIF cliente]` | varchar(20) | Customer tax ID/DNI |
| `Comercializadora` | varchar(100) | Vendor/supplier name |
| `[NIF comercializadora]` | varchar(20) | Vendor tax ID |
| `[Diercción cliente]` | varchar(150) | Customer address (note: typo preserved) |
| `[Población cliente]` | varchar(100) | Customer city |
| `[Provincia cliente]` | varchar(50) | Customer province/state |
| `[CP cliente]` | varchar(5) | Customer postal code |
| `[Base imponible]` | decimal(18,2) | Subtotal before taxes |
| `CUPS` | varchar(100) | Utility point identifier |

### Database Creation Script

The full SQL table creation script is provided in your original prompt. Ensure this table exists before running the extraction script.

## 🔍 CUPS Extraction Logic

The script includes intelligent CUPS (Código Universal del Punto de Suministro) extraction:

1. **Primary**: Checks Azure's `ServiceAddress` field
2. **Fallback**: Searches entire document content for patterns matching `ES + 16-20 digits`

This dual approach ensures maximum extraction success for Spanish energy invoices.

## 🛡️ Error Handling

### Database Connection Failures

If the database is unreachable (firewall, network issues, etc.), the script will:
- Print a warning message
- Continue processing PDFs
- Output extracted data to console instead of database
- **Not crash** or stop execution

### PDF Processing Errors

If a specific PDF fails to process:
- Error is logged with filename and details
- Script continues with remaining PDFs
- Summary shows error count

## 🔒 Security Best Practices

- ✅ **Never commit credentials** to Git repositories
- ✅ Use environment variables for sensitive data (optional enhancement)
- ✅ Parameterized SQL queries prevent SQL injection
- ✅ Windows Authentication (Trusted Connection) recommended for local database

## 🐛 Troubleshooting

### "ODBC Driver not found"

**Solution**: Install ODBC Driver 17 for SQL Server (see [Installation](#-installation))

### "Azure credentials not configured"

**Solution**: Replace `YOUR_ENDPOINT_HERE` and `YOUR_KEY_HERE` in the script

### "Database connection failed"

**Possible causes:**
- SQL Server not running (`services.msc` → Start SQL Server)
- Incorrect server name (check `localhost\SQLEXPRESS` vs just `localhost`)
- Firewall blocking connection (especially for remote Azure SQL)
- Table `[dbo].[Factura]` doesn't exist

### "CUPS not found in document"

**Solution**: 
- Verify PDF quality (not scanned/image-only)
- Check if CUPS exists in the invoice
- Fallback regex looks for `ES` followed by 16-20 digits

### No PDFs found

**Solution**: 
- Verify `./18_Factor` folder exists
- Check PDFs are in folder (not subfolders)
- Ensure files have `.pdf` extension (case-insensitive)

## 📊 Database Connection Strings

### Local SQL Server Express (Windows Authentication)

```
DRIVER={ODBC Driver 17 for SQL Server};
SERVER=localhost\SQLEXPRESS;
DATABASE=facturas;
Trusted_Connection=yes;
```

### Remote Azure SQL (SQL Authentication)

```
DRIVER={ODBC Driver 17 for SQL Server};
SERVER=3431tajamarserver.database.windows.net;
DATABASE=facturas;
UID=adm_alumno;
PWD=Tajamar3431_;
```

## 📝 Future Enhancements

Potential improvements for the project:
- Environment variables for credentials (`.env` file)
- Logging to file instead of just console
- GUI interface for non-technical users
- Support for additional invoice fields (consumption, power contracted, etc.)
- Email notifications on completion
- Duplicate detection (check if invoice already exists)

## 👤 Author

**Oscar Carrasquilla**
- Email: oscar.carrasquilla@ejemplo.com

## 📄 License

This project is for educational purposes as part of the Tajamar course.

## 🙏 Acknowledgments

- Azure Document Intelligence for powerful OCR and data extraction
- Microsoft SQL Server for robust data storage
- Python community for excellent libraries

---

**Last Updated**: 2026-02-12
