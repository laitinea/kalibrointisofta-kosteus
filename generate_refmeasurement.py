# coding=utf-8

import serial
from time import sleep
import subprocess
import numpy as np

"""
Generate some serial measurements to virtual serial port to simulate reference measurement (and, possibly, sensors to be calibrated)
Will create a new port, 
"""

def generate_data():

    # Launch terminal and create a virtual port
    #cmd = 'gnome-terminal -e socat PTY,link=./virtual-tty,raw,echo=0 PTY,link=./serial-port-sim,raw,echo=0'
    #subprocess.call(cmd)

    # Open a serial object
    ser = serial.Serial('/home/laitinea/virtual-tty')

    # While the process is running, generate data to the port
    done = False
    rh = rh_init = 25
    rhstep = 0.01
    rhmax = 95.4

    #rharray = np.linspace(rh,rhmax,rhstep)
    while(not done):

        ser.write(f'{rh/100}\n'.encode('utf_8'))
        rh = rh + rhstep

        print(f'\rWrote {rh/100} to port',end='')
        # If the rh is 30, begin to lower
        # TODO: Nyt vain yksinkertainen nouseva-laskea käyrä: voisiko koettaa tehdä luonnollisemman?
        if(rh > rhmax):
            rhstep = -1*rhstep

        if(rh < rh_init-0.1):
            done = True

        sleep(0.01)

if __name__ == '__main__':
    "For testing"

    generate_data()
