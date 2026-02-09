# Koodit kalibrointisoftalle

Nopea koodipohjan esittely

## calibsoftware.py
- Graafinen käyttöliittymä

## generate_refmeasurement
- Luo virtuaaliseen sarjaporttiin (täytyy luoda ennen käyttöä) dataa, käytetty toiminnallisuuden testaukseen

## get_reference_measurement.py
- Hakee datan vertailuanturilta 

## init_functions.py
- Alustustfunktioita

## logging_functions.py
- Loggaukseen

## main.py
- Ohjelman ajaminen käynnistetään täältä

## moxa_functions
- Koodeja datan lukemiseen Moxalta

## reference_measurements
- Ei käytössä

## sensor.py
- Määrittelee sensor-luokan, johon jokaisen anturin mitattu data tallennetaan


## Toiminta
Ohjelma lukee dataa vertailuanturilta, sekä jokaisesta määritellystä kanavasta HMP-antureille. settings.init-tiedostossa määritellään tarvittavat alkuasetukset. Olellisia ovat erityisesti lowpoint ja highpoint-arvot, joiden avulla ohjelma tietää ollaanko menossa
kosteudessa alaspäin vai ylöspäin, ja milloin kalibrointisykli on valmis (kun mennään lowpoint-alle). 
Ohjelma ajetaan ajamalla tiedosto main.py. Argumenttina voidaan antaa 'lmode', jolloin toiminnallisuutta voidaan testata ilman että yhteys agilentiin tai moxaan tarvitaan. Tällöin ohjelma pyrkii ottamaan yhteyden virtuaaliseen sarjaporttiin (nyt määritetty 
/home/laitinea/serial-port-sim, täytyy vaihtaa -> init_functions.py, rivi 283)
