LOCAL_LIST_MULTI = """\
 - busid 1-10 (04f2:b446)
   Chicony Electronics Co., Ltd : unknown product (04f2:b446)

 - busid 1-2.4.1 (046d:c52b)
   Logitech, Inc. : Unifying Receiver : Rev 2 (046d:c52b)

 - busid 1-3 (0458:706e)
   Standalone Description Only (0458:706e)
"""

REMOTE_LIST_MULTI = """\
Exportable USB devices
======================
 - 10.251.101.16
        1-3: KYE Systems Corp. (Mouse Systems) : unknown product (0458:706e)
           : /sys/devices/pci0000:00/0000:00:14.0/usb1/1-3
           : Miscellaneous Device / ? / Interface Association (ef/02/01)

        1-2.4.1: Logitech, Inc. : Unifying Receiver (046d:c52b)
           : /sys/devices/pci0000:00/0000:00:14.0/usb1/1-2/1-2.4/1-2.4.1
"""

REMOTE_LIST_EMPTY = """\
usbip: info: no exportable devices found on 10.251.101.16
"""

PORT_LIST_STANDARD = """\
Imported USB devices
====================
Port 00: <Port in Use> at Full Speed(12Mbps)
       Primax Electronics, Ltd : Dell Mouse (0461:4e22)
       8-1 -> usbip://192.168.1.10:3240/1-3
           -> remote bus/dev 001/004
Port 01: <Port in Use> at High Speed(480Mbps)
       Logitech, Inc. : Unifying Receiver (046d:c52b)
       -> usbip://my-host.local:3240/1-2.4.1
           -> remote bus/dev 001/005
"""

PORT_LIST_DEGRADED = """\
Imported USB devices
====================
Port 00: <Port in Use> at Full Speed(12Mbps)
       KYE Systems Corp. : unknown product (0458:706e)
       8-1 -> unknown host, remote port and remote busid
           -> remote bus/dev 001/004
Port 01: <Port in Use> at High Speed(480Mbps)
       Logitech, Inc. : Unifying Receiver (046d:c52b)
       -> unknown host, remote port and remote busid
           -> remote bus/dev 001/005
"""

PORT_LIST_IPV6 = """\
Imported USB devices
====================
Port 02: <Port in Use> at Super Speed(5000Mbps)
       SanDisk Corp. : Ultra USB 3.0 (0781:5581)
       9-1 -> usbip://[fe80::1]:3240/2-1.3
           -> remote bus/dev 002/003
"""

PORT_LIST_EMPTY = """\
Imported USB devices
====================
"""
