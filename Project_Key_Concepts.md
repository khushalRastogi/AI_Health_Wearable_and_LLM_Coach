# Key Concepts

## What is an ESP32?

Think of your laptop as a powerful general-purpose computer. An ESP32 is like a tiny specialized computer — the size of a thumb drive — that:

• Runs one program (your code) in an infinite loop
• Has 30+ pins you can connect physical things to
• Has WiFi and Bluetooth built in
• Uses almost no power (can run on a small battery for days)
• Has 520KB of RAM (your laptop has ~16GB — ESP32 is 30,000x less)

This tiny brain is what we'll put in the wearable. It reads the sensor, runs a small ML model, and sends data over WiFi. All of that in something smaller than a credit card.