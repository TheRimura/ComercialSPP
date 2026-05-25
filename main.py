from unittest import result
from cayal.datos import BaseDatos
from tabulate import tabulate

if __name__ == "__main__":
    base_de_datos = BaseDatos()
    
    # Configurar cuántos productos mostrar
    LIMITE_PRODUCTOS = 50  # Cambiar este número para mostrar más o menos productos
    
    # Consulta mejorada para obtener múltiples productos
    resultados = base_de_datos.fetchall(f"""
        SELECT TOP {LIMITE_PRODUCTOS} 
               ProductID,
               ProductName,
               ProductKey,
               Category1,
               Unit,
               CostPrice,
               AvailableForSale
        FROM orgProduct 
        WHERE DeletedOn IS NULL
        ORDER BY ProductID
    """)

    # Mostrar cantidad de productos encontrados
    print(f"\n{'='*100}")
    print(f"Total de productos encontrados: {len(resultados)}")
    print(f"{'='*100}\n")

    # Si hay resultados, mostrar en formato tabla
    if resultados:
        # Preparar datos para tabla
        datos_tabla = []
        for producto in resultados:
            datos_tabla.append([
                producto.get("ProductID", ""),
                producto.get("ProductName", "")[:30],  # Limitar nombre a 30 caracteres
                producto.get("ProductKey", ""),
                producto.get("Category1", ""),
                producto.get("Unit", ""),
                f"${producto.get('CostPrice', 0):.2f}",
                "Sí" if producto.get("AvailableForSale", 0) == 1 else "No"
            ])
        
        # Mostrar tabla con encabezados
        encabezados = ["ID", "Nombre", "Clave", "Categoría", "Unidad", "Costo", "Disponible"]
        print(tabulate(datos_tabla, headers=encabezados, tablefmt="grid", maxcolwidths=[6, 30, 15, 15, 8, 12, 12]))
        print(f"\n{'='*100}\n")
    else:
        print("No se encontraron productos.")
   
        