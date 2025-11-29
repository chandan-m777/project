#include <ArduinoJson.h>
#include <DHT.h>
#include <ESP8266WiFi.h>
#include <PubSubClient.h>

// ----------------------------------------------------------------------------- 
// User configuration 
// ----------------------------------------------------------------------------- 
const char *WIFI_SSID = "YOUR_WIFI_SSID";
const char *WIFI_PASSWORD = "YOUR_WIFI_PASSWORD";

const char *MQTT_BROKER = "192.168.1.50";
const uint16_t MQTT_PORT = 1883;
const char *MQTT_CLIENT_ID = "smart-farm-node-1";
const char *MQTT_SENSOR_TOPIC = "farm/sensors";
const char *MQTT_COMMAND_TOPIC = "farm/commands";

// ----------------------------------------------------------------------------- 
// Hardware pin mapping 
// ----------------------------------------------------------------------------- 
constexpr uint8_t SOIL_MOISTURE_PIN = A0;
constexpr uint8_t DHT_PIN = D4;
constexpr uint8_t RELAY_PIN = D1;

constexpr uint8_t DHT_TYPE = DHT22;

// ----------------------------------------------------------------------------- 
// Runtime constants 
// ----------------------------------------------------------------------------- 
constexpr unsigned long SENSOR_PUBLISH_INTERVAL_MS = 15UL * 1000UL;
constexpr float SOIL_MOISTURE_MAX_ADC = 1023.0;

WiFiClient espClient;
PubSubClient mqttClient(espClient);
DHT dht(DHT_PIN, DHT_TYPE);

bool pumpState = false;
unsigned long lastPublishMillis = 0;

// ----------------------------------------------------------------------------- 
// Forward declarations 
// ----------------------------------------------------------------------------- 
void connectToWiFi();
void connectToMqtt();
void publishSensorPayload();
void handleMqttMessage(char *topic, byte *payload, unsigned int length);
void setPumpState(bool state);

// ----------------------------------------------------------------------------- 
// Arduino lifecycle 
// ----------------------------------------------------------------------------- 
void setup() {
  Serial.begin(115200);
  delay(100);

  pinMode(RELAY_PIN, OUTPUT);
  setPumpState(false);

  dht.begin();

  connectToWiFi();
  mqttClient.setServer(MQTT_BROKER, MQTT_PORT);
  mqttClient.setCallback(handleMqttMessage);
}

void loop() {
  if (WiFi.status() != WL_CONNECTED) {
    connectToWiFi();
  }

  if (!mqttClient.connected()) {
    connectToMqtt();
  }
  mqttClient.loop();

  const unsigned long now = millis();
  if (now - lastPublishMillis > SENSOR_PUBLISH_INTERVAL_MS) {
    publishSensorPayload();
    lastPublishMillis = now;
  }
}

// ----------------------------------------------------------------------------- 
// Connectivity helpers 
// ----------------------------------------------------------------------------- 
void connectToWiFi() {
  Serial.print("Connecting to WiFi: ");
  Serial.println(WIFI_SSID);

  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }

  Serial.println();
  Serial.print("WiFi connected. IP: ");
  Serial.println(WiFi.localIP());
}

void connectToMqtt() {
  Serial.print("Connecting to MQTT broker: ");
  Serial.println(MQTT_BROKER);

  while (!mqttClient.connected()) {
    if (mqttClient.connect(MQTT_CLIENT_ID)) {
      Serial.println("MQTT connected.");
      mqttClient.subscribe(MQTT_COMMAND_TOPIC);
    } else {
      Serial.print("MQTT connection failed, rc=");
      Serial.println(mqttClient.state());
      delay(2000);
    }
  }
}

// ----------------------------------------------------------------------------- 
// Sensor acquisition and publishing 
// ----------------------------------------------------------------------------- 
void publishSensorPayload() {
  float humidity = dht.readHumidity();
  float temperature = dht.readTemperature();

  if (isnan(humidity) || isnan(temperature)) {
    Serial.println("Failed to read from DHT sensor.");
    return;
  }

  int rawSoil = analogRead(SOIL_MOISTURE_PIN);
  float soilPercent = (1.0 - (rawSoil / SOIL_MOISTURE_MAX_ADC)) * 100.0;
  soilPercent = constrain(soilPercent, 0.0, 100.0);

  StaticJsonDocument<256> doc;
  doc["soil_moisture"] = soilPercent;
  doc["temperature"] = temperature;
  doc["humidity"] = humidity;

  char payload[256];
  const size_t bytes = serializeJson(doc, payload);

  const bool published = mqttClient.publish(MQTT_SENSOR_TOPIC, payload, bytes);
  if (published) {
    Serial.print("Published sensor data: ");
    Serial.println(payload);
  } else {
    Serial.println("Failed to publish sensor data.");
  }
}

// ----------------------------------------------------------------------------- 
// MQTT command handling 
// ----------------------------------------------------------------------------- 
void handleMqttMessage(char *topic, byte *payload, unsigned int length) {
  Serial.print("MQTT message on topic ");
  Serial.println(topic);

  StaticJsonDocument<128> doc;
  DeserializationError error = deserializeJson(doc, payload, length);

  if (error) {
    Serial.print("Failed to parse MQTT payload: ");
    Serial.println(error.c_str());
    return;
  }

  if (doc.containsKey("pump_state")) {
    bool requestedState = doc["pump_state"];
    setPumpState(requestedState);
    Serial.print("Pump state set to: ");
    Serial.println(requestedState ? "ON" : "OFF");
  }
}

void setPumpState(bool state) {
  pumpState = state;
  digitalWrite(RELAY_PIN, pumpState ? LOW : HIGH);  // Active LOW relay
}

