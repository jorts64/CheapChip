#include <Wire.h>
#include <Adafruit_INA219.h>
#include <Arduino.h>
#include <TM1637Display.h>
#include <SoftwareSerial.h>
#include <ModbusSerial.h>

const int TxenPin = 3; // -1 disables the feature, change that if you are using an RS485 driver, this pin would be connected to the DE and /RE pins of the driver.
const byte SlaveId = 1;

const int MBC3V3U = 0;
const int MBC3V3I = 1;
const int MBC5VU = 2;
const int MBC5VI = 3;
const int MBC12VU = 4;
const int MBC12VI = 5;
const int MBH3V3U = 6;
const int MBH3V3I = 7;
const int MBH5VU = 8;
const int MBH5VI = 9;
const int MBH12VU = 10;
const int MBH12VI = 11;

SoftwareSerial MySerial(5, 2); // RX, TX
const unsigned long Baudrate = 9600;

// ModbusSerial object
ModbusSerial mb (MySerial, SlaveId, TxenPin);

// Display Module connection pins (Digital Pins)
#define DIO        6
#define CLKH12V    7
#define CLKI2C12V  8
#define CLKH5V     9
#define CLKI2C5V  10
#define CLKH3V3   11
#define CLKI2C3V3 12

const uint8_t SEG_ERR[] = {
  SEG_A | SEG_D | SEG_E | SEG_F | SEG_G,            // E
  SEG_E | SEG_G,                                    // r
  SEG_E | SEG_G,                                    // r
  SEG_A | SEG_B | SEG_C | SEG_D | SEG_E | SEG_F     // O
  };


TM1637Display displayH12V(CLKH12V, DIO);
TM1637Display displayI2C12V(CLKI2C12V, DIO);
TM1637Display displayH5V(CLKH5V, DIO);
TM1637Display displayI2C5V(CLKI2C5V, DIO);
TM1637Display displayH3V3(CLKH3V3, DIO);
TM1637Display displayI2C3V3(CLKI2C3V3, DIO);

Adafruit_INA219 ina219C12V(0x41);
Adafruit_INA219 ina219C5V(0x44); 
Adafruit_INA219 ina219C3V3(0x40);

const int analogInPinU3V3 = A1; 
const int analogInPinU5V = A3;  
const int analogInPinU12V = A7; 

const int analogInPinI3V3 = A0; 
const int analogInPinI5V = A2;  
const int analogInPinI12V = A6; 


// Sensibilidad del sensor en V/A
float SENSIBILITY = 0.185;   // Modelo 5A
//float SENSIBILITY = 0.100; // Modelo 20A
//float SENSIBILITY = 0.066; // Modelo 30A

float V03V3 = 2.430;
float V05V = 2.374 ;
float V012V = 2.474;

float C12Vshuntvoltage = 0;
float C12Vbusvoltage = 0;
float C12Vcurrent_mA = 0;
float C12Vloadvoltage = 0;
float C12Vpower_mW = 0;

float C5Vshuntvoltage = 0;
float C5Vbusvoltage = 0;
float C5Vcurrent_mA = 0;
float C5Vloadvoltage = 0;
float C5Vpower_mW = 0;

float C3V3shuntvoltage = 0;
float C3V3busvoltage = 0;
float C3V3current_mA = 0;
float C3V3loadvoltage = 0;
float C3V3power_mW = 0;

int U3V3sensorValue = 0;        
int U3V3outputValue = 0;    
int U5VsensorValue = 0;        
int U5VoutputValue = 0;    
int U12VsensorValue = 0;        
int U12VoutputValue = 0;    

int I3V3 = 0;
int I5V = 0;
int I12V = 0;


int muestras=200;

long ts;

void setup(void) 
{

  pinMode(4,INPUT);

  MySerial.begin (Baudrate); // works on all boards but the configuration is 8N1 which is incompatible with the MODBUS standard
  // prefer the line below instead if possible
  // MySerial.begin (Baudrate, MB_PARITY_EVEN);

  mb.config (Baudrate);
  mb.setAdditionalServerData ("FONT ATX"); // for Report Server ID function (0x11)


  // Add SensorIreg register - Use addIreg() for analog Inputs
  mb.addIreg (MBC3V3U);
  mb.addIreg (MBC3V3I);
  mb.addIreg (MBC5VU);
  mb.addIreg (MBC5VI);
  mb.addIreg (MBC12VU);
  mb.addIreg (MBC12VI);
  mb.addIreg (MBH3V3U);
  mb.addIreg (MBH3V3I);
  mb.addIreg (MBH5VU);
  mb.addIreg (MBH5VI);
  mb.addIreg (MBH12VU);
  mb.addIreg (MBH12VI);

  Serial.begin(115200);
  uint32_t currentFrequency;
  
  // Iniciar los INA219
  ina219C12V.begin();  //por defecto, inicia a 32V y 2A
  ina219C5V.begin();   //por defecto, inicia a 32V y 2A
  ina219C3V3.begin();  //por defecto, inicia a 32V y 2A

  // Opcionalmente, cambiar la sensibilidad del sensor
  //ina219.setCalibration_32V_1A();
  //ina219.setCalibration_16V_400mA();

  Serial.println("INA219 iniciados...");

  displayH12V.setBrightness(0x0f);
  displayI2C12V.setBrightness(0x0f);
  displayH5V.setBrightness(0x0f);
  displayI2C5V.setBrightness(0x0f);
  displayH3V3.setBrightness(0x0f);
  displayI2C3V3.setBrightness(0x0f);

  ts = millis();
}

void loop(void) 
{
  
  // Call once inside loop() - all magic here
  mb.task();

 
  // Obtener mediciones
  C12Vshuntvoltage = ina219C12V.getShuntVoltage_mV();
  C12Vbusvoltage = ina219C12V.getBusVoltage_V();
  C12Vcurrent_mA = ina219C12V.getCurrent_mA();
  C12Vpower_mW = ina219C12V.getPower_mW();
  C12Vloadvoltage = C12Vbusvoltage + (C12Vshuntvoltage / 1000);

  C5Vshuntvoltage = ina219C5V.getShuntVoltage_mV();
  C5Vbusvoltage = ina219C5V.getBusVoltage_V();
  C5Vcurrent_mA = ina219C5V.getCurrent_mA();
  C5Vpower_mW = ina219C5V.getPower_mW();
  C5Vloadvoltage = C5Vbusvoltage + (C5Vshuntvoltage / 1000);

  C3V3shuntvoltage = ina219C3V3.getShuntVoltage_mV();
  C3V3busvoltage = ina219C3V3.getBusVoltage_V();
  C3V3current_mA = ina219C3V3.getCurrent_mA();
  C3V3power_mW = ina219C3V3.getPower_mW();
  C3V3loadvoltage = C3V3busvoltage + (C3V3shuntvoltage / 1000);

  U3V3sensorValue = analogRead(analogInPinU3V3);
  U3V3outputValue = map(U3V3sensorValue, 0, 1023, 0, 5000);    // max 5V

  U5VsensorValue = analogRead(analogInPinU5V);
  U5VoutputValue = map(U5VsensorValue, 0, 1023, 0, 6000);    // max 6V

  U12VsensorValue = analogRead(analogInPinU12V);
  U12VoutputValue = map(U12VsensorValue, 0, 1023, 0, 15000);    // max 15V

  I3V3=obten_corriente(muestras, analogInPinI3V3, V03V3);  
  I5V=obten_corriente(muestras, analogInPinI5V, V05V);  
  I12V=obten_corriente(muestras, analogInPinI12V, V012V);  

  
  // Mostrar mediciones
  
  C12Vcurrent_mA = max(0,C12Vcurrent_mA);
  C5Vcurrent_mA = max(0,C5Vcurrent_mA);
  C3V3current_mA = max(0,C3V3current_mA);

  displayH12V.showNumberDecEx(I12V, (0x80), true);
  displayI2C12V.showNumberDecEx(C12Vcurrent_mA, (0x80), true);
  displayH5V.showNumberDecEx(I5V, (0x80), true);
  displayI2C5V.showNumberDecEx(C5Vcurrent_mA, (0x80), true);
  displayH3V3.showNumberDecEx(I3V3, (0x80), true);
  displayI2C3V3.showNumberDecEx(C3V3current_mA, (0x80), true);

  mb.Ireg (MBC3V3U, C3V3busvoltage);
  mb.Ireg (MBC3V3I, C3V3current_mA);
  mb.Ireg (MBC5VU,  C5Vbusvoltage);
  mb.Ireg (MBC5VI,  C5Vcurrent_mA);
  mb.Ireg (MBC12VU, C12Vbusvoltage);
  mb.Ireg (MBC12VI, C12Vcurrent_mA);

  mb.Ireg (MBH3V3U, U3V3outputValue);
  mb.Ireg (MBH3V3I, I3V3);
  mb.Ireg (MBH5VU,  U5VoutputValue);
  mb.Ireg (MBH5VI,  I5V);
  mb.Ireg (MBH12VU, U12VoutputValue);
  mb.Ireg (MBH12VI, I12V);

  if (millis() > ts + 2000) {


    ts = millis();

    Serial.println("");
  
    Serial.println("Canales INA219");
  
    Serial.println("Canal 3V3");
    Serial.print("Bus Voltaje:   "); Serial.print(C3V3busvoltage); Serial.println(" V");
    Serial.print("Shunt Voltaje: "); Serial.print(C3V3shuntvoltage); Serial.println(" mV");
    Serial.print("Load Voltaje:  "); Serial.print(C3V3loadvoltage); Serial.println(" V");
    Serial.print("Corriente:     "); Serial.print(C3V3current_mA); Serial.println(" mA");
    Serial.print("Potencia:      "); Serial.print(C3V3power_mW); Serial.println(" mW");
    Serial.println("");

    Serial.println("Canal 5V");
    Serial.print("Bus Voltaje:   "); Serial.print(C5Vbusvoltage); Serial.println(" V");
    Serial.print("Shunt Voltaje: "); Serial.print(C5Vshuntvoltage); Serial.println(" mV");
    Serial.print("Load Voltaje:  "); Serial.print(C5Vloadvoltage); Serial.println(" V");
    Serial.print("Corriente:     "); Serial.print(C5Vcurrent_mA); Serial.println(" mA");
    Serial.print("Potencia:      "); Serial.print(C5Vpower_mW); Serial.println(" mW");
    
    Serial.println("Canal 12V");
    Serial.print("Bus Voltaje:   "); Serial.print(C12Vbusvoltage); Serial.println(" V");
    Serial.print("Shunt Voltaje: "); Serial.print(C12Vshuntvoltage); Serial.println(" mV");
    Serial.print("Load Voltaje:  "); Serial.print(C12Vloadvoltage); Serial.println(" V");
    Serial.print("Corriente:     "); Serial.print(C12Vcurrent_mA); Serial.println(" mA");
    Serial.print("Potencia:      "); Serial.print(C12Vpower_mW); Serial.println(" mW");

    Serial.println("Canales ACS712");
  
    Serial.println("Canal 3V3");
    Serial.print("sensor:    ");
    Serial.println(U3V3sensorValue);
    Serial.print("Voltaje:   ");
    Serial.print(U3V3outputValue);
    Serial.println(" mV");
    Serial.print("Corriente: ");
    Serial.print(I3V3); 
    Serial.println(" mA");
  
    Serial.println("Canal 5V");
    Serial.print("sensor:    ");
    Serial.println(U5VsensorValue);
    Serial.print("Voltaje:   ");
    Serial.print(U5VoutputValue);
    Serial.println(" mV");
    Serial.print("Corriente: ");
    Serial.print(I5V); 
    Serial.println(" mA");
  
    Serial.println("Canal 12V");
    Serial.print("sensor:    ");
    Serial.println(U12VsensorValue);
    Serial.print("Voltaje:   ");
    Serial.print(U12VoutputValue);
    Serial.println(" mV");
    Serial.print("Corriente: ");
    Serial.print(I12V); 
    Serial.println(" mA");
  }
}

int obten_corriente(int n_muestras, int analogInPin, float V0)
{
  float voltajeSensor;
  float corriente=0;
  int ImA = 0;
  for(int i=0;i<n_muestras;i++) {
    voltajeSensor = analogRead(analogInPin) * (5.0 / 1023.0); //lectura del sensor    
    corriente=corriente+(voltajeSensor-V0)/SENSIBILITY; //Ecuación para obtener la corriente
   }
   corriente=-corriente/n_muestras;
   ImA = max(0,corriente*1000);
   return(ImA);
}
