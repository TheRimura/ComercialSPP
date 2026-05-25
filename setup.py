import setuptools
from setuptools import setup, find_packages

setup(
    name='cayal',
    version='0.1',
    packages=setuptools.find_packages(),  # Incluye la carpeta y submódulos de cayal
    install_requires=[
        # Aquí puedes incluir cualquier dependencia que necesites
        'ttkbootstrap', 'Pillow', 'pyodbc', 'bcrypt' # Agrega otras dependencias necesarias aquí
    ],
    package_data={
        'cayal': ['iconos/*'], #incluye todos los iconos
    },
    description='Bibliotecas usadas en la creación de proyectos de carnes cayal',
    author='Miner Canseco',
    author_email='miner_canseco@hotmail.com',
    url='https://github.com/minercanseco/cayal',  # URL de tu repositorio

)