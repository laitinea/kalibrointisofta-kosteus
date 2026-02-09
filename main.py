# coding=utf-8
import tkinter as tk
import matplotlib
import sys
import logging
import os
import datetime

from calibsoftware import CalibSoftware
from init_functions import init_settings
from logging_functions import make_logger

matplotlib.use('TkAgg')


"""
Kosteusantureiden kalibrointisoftan päämoduuli. Ohjelma alustaa, mittaa, piirtää kuvaajaa
mittauksista reaaliajassa ja tallentaa mittaustulokset haluttuun sijaintiin. 

Tällä hetkellä antureiden lukeminen tapahtuu komentoriviltä

Antti Laitinen
antti.laitinen@fmi.fi

"""

# TODO: Erityistapausten tarkastelu jossain vaiheessa
#       Sensoreiden tarkastelu
#       Nyt jos luetaan sensorit tiedostolta, jos yksi rivi välissä tyhjää kuinka toimitaan?

# TODO: Jossain saattaa vielä olla sensortype == 'A': Tämä on jäänne siitä kun ohjelman oli tarkoitus kalibroida sekä
#       digitaaliset että analogiset. Nyt tämä ohjelma ajaa vain analogiset, joten tämä if-else on turha. Näitä voi
#       poistaa (siten että ohjelma toimii kuten se toimisi jos sensortype == 'A').

if __name__ == '__main__':

    # Create logger
    logger = make_logger('main')
    logger.info('Aloitetaan')

    # Try to parse command line arguments for debug option
    try:
        if str(sys.argv[1]) == 'lmode':
            lmode = True
            print('Local mode activated')
            logger.info('Local mode aktivoitu')
        else:
            lmode = False

    except IndexError:
        lmode = False

    # Initialize the settings
    settings = init_settings(logger, lmode)

    # TODO: Onko tämä paras tarkastelu (Jos tiedostoa ei löydy tai agilentiin ei yhteyttä -> suljetaanko suoraan?)
    if not settings:
        sys.exit('0')

    # Launch the GUI and the software
    root = tk.Tk()
    root.title('Kalibrointisofta')
    app = CalibSoftware(root, settings)
    root.mainloop()
