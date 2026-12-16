DASHBOARD_GROUPS = {

    "Identificación (Versiones - IDs)": [
        "Check PCB ID",
        "CBHW Version",
        "CBSW Version",
        "ABHW Version",
        "ABSW Version",
        "Kernel Version",
        "CPU info",
        "AB Mrcthreshold",
    ],

    "Sensores": [
        "Thermal Port 0",
        "Thermal Port 4",
        "AB CPU TEMP",
        "ADC",
        "cursens_12vtoj6",
        "cursens_hsbridge",
        "cursens_ab3v3",
        "cursens_ab5v",
        "cursens_12vtoab",
    ],

    "Memoria y Almacenamiento": [
        "DDR Set Test",
        "DDR Get Result",
        "EMMC-8bit",
        "EMMC-4bit",
        "SDIO",
        "SATA Set port 1",
        "SATA Get port 1",
        "SATA Set Port 2",
        "SATA Get Port 2",
    ],

    "Comunicación": [
        "UART",
        "I2C",
        "SPI",
        "I2S",
        "SMBus",
        "LPC",
        "GPIO",
        "PWM",
    ],

    "USB - PCIE": [

        # PCIE
        "PCIe number of port",
        "PCIe Iperf Test",

        # USB3
        "USB3_3 number of port",
        "USB3_3 Iperf Test",

        # Cambio de modo
        "USB3 to USB2",
        "USB3_2 number of port",
        "USB3_2 Iperf Test",
        
        # USB2
        "USB2 number of port",
        "USB2 Iperf Test",

        # Regreso
        "USB2 to USB3",
    ],

    "Multimedia": [
        "CSI",
        "HDMI",
    ],

    "Fixture": [
        "Check ABL",
        "AB Erase DID",
        "AB Power Off",
    ]
}