# coding=utf-8

"""
Make the function to to get measurement from moxa here
"""

import socket
from socket import timeout
from time import sleep
import numpy as np

# Tämän voisi lukea tiedostosta suoraan
#moxa_ip = '193.166.214.241'
moxa_ip = '192.168.127.254'

def measure_digital_test(sock, N=1):

    """""
    # Empty buffer if there is anything
    #print('Tyhjennetään socket')
    #while sock.recv(1024).decode() != '':
    #    pass
    End = '\n'
    data = sock.recv(1024).decode()
    print(data)
    while(data != ''):
        data = sock.recv(1024).decode()
        print(data)
        if('' in data.split(End)):
            print('Empty in data!')
            break

    print('Sitten jatketaan')
    # Read the data
    total_data = [];
    data = ''
    End = '\n'
    while True:
        print('Haetaan data')
        data = sock.recv(1024).decode()
        print(f'Data here is {data}')
        if End in data:
            total_data.append(data[:data.find(End)])
            break
        total_data.append(data)
        if len(total_data) > 1:
            # check if end_of_data was split
            last_pair = total_data[-2] + total_data[-1]
            if End in last_pair:
                total_data[-2] = last_pair[:last_pair.find(End)]
                total_data.pop()
                break
    data =  ''.join(total_data)
    """""

    End = '\n'

    data = []


    total_data = sock.recv(1024).decode()
    #print(f'Total data on {total_data}')

    rows = total_data.split(End)
    #if(rows[-1] and (len(row.split(End) == 3))):
    if(End in rows[-1]):
        data = rows[-1]
    else:
        data = rows[-2]

    #print(f'Data on {data}')

    try:
        splitted = data.split(';')
        sid = splitted[1]
        temp = float(splitted[2].strip())
        RH = float(splitted[3].strip())

    except IndexError:
        sid, temp, RH = [np.nan, np.nan, np.nan]

    return [sid, temp, RH]

def measure_digital(sock, N=1):

    # Tyhjennetään socket ensin
    empty_socket(sock)

    temps = []
    RHs = []
    sid = None
    for n in np.arange(N):
        sleep(2)
        data = ''
        end = b'\n'
        byte = ''
        while byte != end:
            byte = sock.recv(1)
            data = data + byte.decode()

        """"
        while(read_unsuccesfull):
            try:
                splitted = data.split(';')
                sid = splitted[1]
                temp = float(splitted[2].strip())
                RH = float(splitted[3].strip())
    
                read_unsuccesfull = False
    
            except IndexError:
                sleep(2.1)
    
                data = sock.recv(1024).decode()
                continue
                sid, temp, RH = [np.nan, np.nan, np.nan]
        """

        splitted = data.split(';')
        sid = splitted[1]
        temp = float(splitted[2].strip())
        RH = float(splitted[3].strip())

        temps.append(temp)
        RHs.append(RH)

    return [sid, np.mean(temps), np.mean(RHs), np.std(temps), np.std(RHs)]

def empty_socket(sock):

    orig_timeout = sock.gettimeout()
    sock.settimeout(0.01)
    while True:

        try:
            _ = sock.recv(1)
        except socket.timeout:
            break

    sock.settimeout(orig_timeout)

    return


def initialize_socket(port):

    #print(f'Testataan portti {port}')
    port = port + 9900
    #print(f'Ja moxan vastaava portti {port}')
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.connect((moxa_ip, port))
    sock.settimeout(3)

    #print('Yhteys toimi :)')
    try:
        sid, temp, RH, tempe, RHe = measure_digital(sock)
    except timeout:
        return False

    return (sock, sid)

def test_moxa_connection():

    """Test the connection to all the moxa ports"""
    print('Testataan yhteyttä Moxaan...')
    for port in range(16):
        print(f'\rTestataan porttia {port+1}', end='')
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(10)
        try:
            sock.connect((moxa_ip, 9900+port+1))
            sock.settimeout(None)
            sock.close()
        except:
            print(f'Ongelma moxan portissa {port+1}, ei yhteyttä')
            return False

    print('\n')

    return True

if __name__ == '__main__':

    print('Testataan yhteys')
    test_moxa_connection()

    port = 1
    #sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    #sock.connect((moxa_ip, port))
    #sock.settimeout(3)

    """
    sockets = []
    for port in range(16):
        sdata = initialize_socket(port+1)
        if not sdata:
            print(f'Ei anturia portissa {port+1}')
        else:
            print(f'Portissa {port+1} kiinni anturi {sdata[1]}')

        print('Odotetaan 5 s')
        sleep(5)
    
    """

    socks = []

    for port in [1,2,3]:
        sock, sid1 = initialize_socket(port)
        socks.append(sock)

    sleep(10)

    i=0
    while i < 10:

        for j, sock in enumerate(socks):
            skid, temp, RH, tempe, RHe = measure_digital(sock, N=5)
            print(f'\rPortti {j+1} on {temp}, i on {i}, temp error on {tempe}', end='')
        i += 1

    sock.close()
