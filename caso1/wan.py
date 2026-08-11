#!/usr/bin/env python3

from mininet.net import Mininet
from mininet.cli import CLI
from mininet.log import setLogLevel, info
from mininet.node import OVSBridge

cant_sucursales = int(input("Ingrese el numero de sucursales: "))
hosts_por_sucursal = int(input("Ingrese el numero de hosts por sucursal: "))


def emptyNet():
    net = Mininet()

    info('*** Agregando router central\n')
    r0 = net.addHost('r0')

    routers = {}
    switches = {}
    hosts = {}

    info('*** Agregando routers de sucursal\n')
    for i in range(1, cant_sucursales + 1):
        routers[i] = net.addHost(f'r{i}')

    info('*** Agregando switches LAN\n')
    for i in range(1, cant_sucursales + 1):
        switches[i] = net.addSwitch(f's{i}', cls=OVSBridge)

    info('*** Agregando hosts\n')
    for i in range(1, cant_sucursales + 1):
        hosts[i] = []
        for j in range(1, hosts_por_sucursal + 1):
            h = net.addHost(f'h{i}_{j}')
            hosts[i].append(h)

    info('*** Tirando cables WAN\n')
    for i in range(1, cant_sucursales + 1):
        net.addLink(r0, routers[i])

    info('*** Tirando cables LAN\n')
    for i in range(1, cant_sucursales + 1):
        net.addLink(routers[i], switches[i])
        for h in hosts[i]:
            net.addLink(switches[i], h)

    info('*** Iniciando red\n')
    net.start()

    info('*** Limpiando IPs automaticas\n')
    for i in range(cant_sucursales):
        r0.cmd(f'ip addr flush dev r0-eth{i}')

    for i in range(1, cant_sucursales + 1):
        # WAN del router de sucursal
        routers[i].cmd(f'ip addr flush dev r{i}-eth0')
        # LAN del router de sucursal
        routers[i].cmd(f'ip addr flush dev r{i}-eth1')

    for i in range(1, cant_sucursales + 1):
        for j in range(1, hosts_por_sucursal + 1):
            hosts[i][j - 1].cmd(f'ip addr flush dev h{i}_{j}-eth0')

    info('*** Configurando IPs WAN y LAN\n')
    for i in range(1, cant_sucursales + 1):
        # red WAN /29 de la sucursal i
        # suc 1: 192.168.100.0/29
        # suc 2: 192.168.100.8/29
        # suc 3: 192.168.100.16/29
        base_wan = (i - 1) * 8

        ip_router_sucursal_wan = base_wan + 1   # primera utilizable
        ip_router_central_wan = base_wan + 6    # ultima utilizable

        r0.cmd(f'ip addr add 192.168.100.{ip_router_central_wan}/29 dev r0-eth{i-1}')

        routers[i].cmd(f'ip addr add 192.168.100.{ip_router_sucursal_wan}/29 dev r{i}-eth0')
        routers[i].cmd(f'ip addr add 10.0.{i}.1/24 dev r{i}-eth1')

    info('*** Configurando IPs de hosts y gateway\n')
    for i in range(1, cant_sucursales + 1):
        for j in range(1, hosts_por_sucursal + 1):
            # ultima IP utilizable de la /24 para el ultimo host, decreciendo hacia atras
            ip_host = 254 - (hosts_por_sucursal - j)
            hosts[i][j - 1].cmd(f'ip addr add 10.0.{i}.{ip_host}/24 dev h{i}_{j}-eth0')
            hosts[i][j - 1].cmd(f'ip route add default via 10.0.{i}.1')

    info('*** Activando forwarding\n')
    r0.cmd('sysctl -w net.ipv4.ip_forward=1')
    for i in range(1, cant_sucursales + 1):
        routers[i].cmd('sysctl -w net.ipv4.ip_forward=1')

    info('*** Agregando rutas estaticas en router central\n')
    for i in range(1, cant_sucursales + 1):
        base_wan = (i - 1) * 8
        ip_router_sucursal_wan = base_wan + 1
        r0.cmd(f'ip route add 10.0.{i}.0/24 via 192.168.100.{ip_router_sucursal_wan}')

    info('*** Agregando rutas por defecto en routers de sucursal\n')
    for i in range(1, cant_sucursales + 1):
        base_wan = (i - 1) * 8
        ip_router_central_wan = base_wan + 6
        routers[i].cmd(f'ip route add default via 192.168.100.{ip_router_central_wan}')

    info('*** Running CLI\n')
    CLI(net)

    info('*** Stopping network\n')
    net.stop()


if __name__ == '__main__':
    setLogLevel('info')
    emptyNet()