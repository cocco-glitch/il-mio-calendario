"""N59 (27/12/2026, trovato da D): i dati rovinati col layout nuovo acceso. È il punto A di forma_dati.py, dentro i livelli nuovi: Home, Studio, Calendario, Biblioteca, Wind, Impostazioni.
Uso: python3 test/forma_rami.py"""
import os, runpy
os.environ['PARTE'] = '2'
runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'forma_dati.py'), run_name='__main__')
