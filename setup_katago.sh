#!/bin/bash

echo "Downloading KataGo 1.15.0 for Linux..."
wget https://github.com/lightvector/KataGo/releases/download/v1.15.0/katago-v1.15.0-eigenlinux-x64.zip -O katago.zip
unzip katago.zip -d katago-bin
rm katago.zip
chmod +x katago-bin/katago

echo "Downloading 18-block Neural Net (Fast & Strong)..."
wget https://media.katagotraining.org/uploaded/networks/models/kata1/kata1-b18c384nbt-s9131461376-d4023259066.bin.gz -O default_model.bin.gz

echo "Creating default config..."
# We assume gtp.cfg is already copied, but if not:
if [ ! -f gtp.cfg ]; then
    ./katago-bin/katago genconfig -model default_model.bin.gz -output gtp.cfg
fi

echo "Setup Complete! executable is at ./katago-bin/katago"
