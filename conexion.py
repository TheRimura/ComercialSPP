import pyodbc

conexion = pyodbc.connect(
    'DRIVER={ODBC Driver 18 for SQL Server};'
    'SERVER=MSI;'
    'DATABASE=ComercialSP;'
    'Trusted_Connection=yes;'
    'TrustServerCertificate=yes;'
)

print("Conexión exitosa")
