#!/usr/bin/python
# -*- coding: utf-8 -*-

import clr
clr.AddReference("System.IO.Compression.FileSystem")
clr.AddReference('System.Windows.Forms')
clr.AddReference('System.IO')
clr.AddReference('System.Runtime')
clr.AddReference('System')
clr.AddReference('Microsoft.VisualBasic')
clr.AddReference('System.Data')
clr.AddReference('System.Net')
import System
from System.Windows.Forms import*
from System.Text.RegularExpressions import*
from System.Diagnostics import *
from System.IO import *
from System.Runtime import *
from System import *
from Microsoft.VisualBasic import Interaction
from System.Data import*
from System.Data.SqlClient import*
from System.Collections.Generic import*
from datetime import *
from System.Net import *
from System.Diagnostics import *
from System.ComponentModel import *
from System import Decimal
from System.Threading import Thread, ThreadStart
from System import Guid

clr.AddReference('HtmlAgilityPack')
from HtmlAgilityPack import *
from funciones_acceso_facil import Funciones

class Informe(Funciones):

    Plantilla = None
    Tablas = {}
    Directorio_Plantillas = None

    def __init__(self, gl, cmn, directorio_plantillas, plantilla = None):

        self.gl = gl 
        self.xe = self.gl['main'].XEngineLib
        self.conexion = self.gl['conn']
        self.cmn = cmn

        self.ruta_carpeta_af = Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86) + "\\Compac\\ComercialSP\\RTSoft\\AccesoFacil\\"
        self.ruta_iconos_comercial = Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86) + "\\Compac\\ComercialSP\\Icons\\"
        self.ruta_origen_modulos = '\\\CCAYAL\Bibliotecas\CarnesCayal\Modulos\\'
        self.ruta_carpeta_consultas = '\\\\ccayal\\Bibliotecas\\CarnesCayal\\Consultas\\'
        self.ruta_plantillas_af = Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86) + "\\Compac\\ComercialSP\\RTSoft\\AccesoFacil\\plantillas\\"
        self.ruta_reportes_html_af = Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86) + "\\Compac\\ComercialSP\\RTSoft\\AccesoFacil\\reportes_html\\"

        self.Plantilla = plantilla
        self.Directorio_Plantillas = directorio_plantillas

    def crear_informe_modulo(self):

        parametros = self.crear_parametros_contpaqi()

        modulo = parametros['id_modulo']
        parametro_consulta = parametros['id_principal']

        info_plantilla = self.__buscarPlantillaModulo(modulo)

        if info_plantilla:
            consulta = info_plantilla['consulta']
            plantilla = info_plantilla['plantilla']

            info_tabla = self.buscar_tabla(consulta, [('@Parametro', parametro_consulta)])
            
            self.Tablas['principal'] = info_tabla

            self.Plantilla = self.crear_ruta_completa(self.ruta_plantillas_af, plantilla)

            nombre = '{0}.html'.format(parametro_consulta)
            ruta_archivo_html = self.crear_ruta_completa(self.ruta_reportes_html_af, nombre)
            
            self.CrearArchivo(ruta_archivo_html)

            return ruta_archivo_html

    def __buscarPlantillaModulo(self, modulo):
        
        info_plantilla = self.buscar_tabla('SELECT Consulta, Plantilla FROM zvwConsultasDeImpresion WHERE ModuloID =  @ModuloID',
                                           [('@ModuloID', modulo)])
        if info_plantilla.Rows.Count == 0:
            self.mostrar_mensaje('No existe definida una consulta de impresión para el modulo actual, favor de consultar con el Administrador.')
            return False
        
        consulta = info_plantilla.Rows[0]['Consulta']
        plantilla = info_plantilla.Rows[0]['Plantilla']
       
        if not plantilla:
            self.mostrar_mensaje('No existe definida una plantilla de impresión para el modulo actual en la base de datos.')
            return False
        
        # valida que exista el directorio plantillas y reportes_html en el directorio af si no es asi crealo
        if not self.valida_existencia_directorio(self.ruta_plantillas_af):
            self.crear_directorio_af('plantillas')
        
        if not self.valida_existencia_directorio(self.ruta_reportes_html_af):
            self.crear_directorio_af('reportes_html')

        # valida que exista el archivo en el directorio af si no es asi copialo desde el la ruta del servidor
        if not self.valida_existencia_archivo(self.ruta_carpeta_af, plantilla):
            
            if not self.valida_existencia_archivo(self.Directorio_Plantillas, plantilla):
                self.mostrar_mensaje('No existe la plantilla ni en el servidor ni el directorio de af. Contate al Administrador.')
                return
            
            self.copiar_archivo_a_directorio_af(self.Directorio_Plantillas, plantilla, 'plantillas')


        return {'consulta':consulta, 'plantilla':plantilla}


    def __llenarPlantilla(self, plantilla, registro, idx = None):
        idx = 0 if not idx else idx

        expresion = r'\[(?<referencia>[\w\:]*)\]'
        re = Regex(expresion, RegexOptions.IgnoreCase)

        for match in re.Matches(plantilla):

            referencia = match.Groups['referencia'].Value
            separacion = referencia.split(':')
            tablaNombre = (None if len(separacion)
                           < 2 else separacion[0])
            campoNombre = (separacion[0] if len(separacion)
                           < 2 else separacion[1])

            regDef = registro
            if tablaNombre:
                regDef = None
                if self.Tablas.get(tablaNombre):
                    tabla = self.Tablas[tablaNombre]
                    if tabla.Rows.Count > 0:
                        regDef = tabla.Rows[idx]
            valor = '¿{0}?'.format(campoNombre)
            if regDef:
                if regDef.Table.Columns.Contains(campoNombre):
                    valor = regDef[campoNombre].ToString()

            plantilla = plantilla.Replace(match.Value, valor)

        return plantilla

    def CrearArchivo(self, archivo):

        contenido = File.ReadAllText(self.Plantilla)
        
        documento = HtmlDocument()
        documento.LoadHtml(contenido)
        
        detalles = documento.DocumentNode.SelectNodes(r'//detalle')

        diccionario = {}
        
        if not detalles:
            self.mostrar_mensaje(r'No se encontraron detalles en el documento. la plantilla debe contener una etiqueda <detalle></detalle>'+
                                 'por cada tabla a insertar en la plantilla.')
        else:
                
            for detalle in detalles:
                
                nombre = detalle.GetAttributeValue('nombre', 'principal')
                
                htmlReemplazo = '<!--det{0}-->'.format(nombre)
                nodoSuperior = detalle.ParentNode
                nodoReemplazo = HtmlNode.CreateNode(htmlReemplazo)
                nodoSuperior.ReplaceChild(nodoReemplazo, detalle)

                lista = []

                tabla = self.Tablas.get(nombre)
                if not tabla: continue

                for i, reg in enumerate(tabla.Rows):
                    nodo = detalle.OuterHtml
                    nodo = self.__llenarPlantilla(nodo, reg, i)
                    lista.append(nodo)
                
                diccionario[htmlReemplazo] = '\n'.join(lista)

            encabezado = documento.DocumentNode.OuterHtml
            encabezado = self.__llenarPlantilla(encabezado, self.Tablas['principal'].Rows[0])

            for detalle in diccionario:
                encabezado = encabezado.Replace(detalle, diccionario[detalle])

            File.WriteAllText(archivo, encabezado)
