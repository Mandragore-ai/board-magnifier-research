/*
  Chariot Mandragore — lecture de 4 mécanismes de souris à boule par un ESP32.

  Carte   : ESP32 "classique" (ESP32-WROOM / DevKit V1). Il a 8 compteurs
            matériels (PCNT) : 4 souris x 2 axes. Les ESP32-S2/S3/C3 en ont
            moins : ils ne conviennent pas pour 4 souris.
  Biblio  : ESP32Encoder (madhephaestus), à installer depuis le gestionnaire
            de bibliothèques de l'IDE Arduino.

  Envoi   : toutes les 5 ms, un paquet UDP texte  "MS1 x0 y0 x1 y1 x2 y2 x3 y3"
            (crans cumulés) vers le PC qui fait tourner odometrie_souris.py
            --source esp32. Les mêmes valeurs sortent aussi sur le port série.

  Câblage : chaque axe de souris a deux capteurs infrarouges (phases A et B)
            face à sa roue ajourée. Leurs signaux (0-5 V) passent par une porte
            d'un 74LVC14 alimenté en 3,3 V (entrées tolérantes 5 V, et il
            remet les fronts au propre), puis vont sur les broches ci-dessous.
            La carte de la souris reste alimentée en 5 V (broche 5V/VIN de
            l'ESP32) pour allumer ses diodes infrarouges.
*/
#include <WiFi.h>
#include <WiFiUdp.h>
#include <ESP32Encoder.h>

// ---- à adapter -------------------------------------------------------------
const char *WIFI_NOM = "MonWifi";
const char *WIFI_MDP = "MotDePasse";
const char *PC_IP = "255.255.255.255";  // ou l'IP du PC (plus fiable que la diffusion)
const uint16_t PC_PORT = 5007;
const uint32_t PERIODE_MS = 5;

// broches {X_A, X_B, Y_A, Y_B} pour chaque souris
// (34, 35, 36, 39 sont des entrées seules : parfait ici, le 74LVC14 pilote la ligne)
const int BROCHES[4][4] = {
  {32, 33, 25, 26},
  {27, 14, 13, 4},
  {34, 35, 36, 39},
  {16, 17, 18, 19},
};
// ---------------------------------------------------------------------------

ESP32Encoder codeurs[8];
WiFiUDP udp;

void setup() {
  Serial.begin(115200);
  // pas de résistance de tirage interne : le 74LVC14 pilote les lignes
  ESP32Encoder::useInternalWeakPullResistors = puType::none;  // anciennes versions : NONE
  for (int s = 0; s < 4; s++) {
    for (int axe = 0; axe < 2; axe++) {
      ESP32Encoder &c = codeurs[2 * s + axe];
      c.attachFullQuad(BROCHES[s][2 * axe], BROCHES[s][2 * axe + 1]);
      c.setFilter(250);  // ignore les parasites de moins de ~3 µs
      c.clearCount();
    }
  }
  WiFi.mode(WIFI_STA);
  WiFi.setSleep(false);  // latence régulière
  WiFi.begin(WIFI_NOM, WIFI_MDP);
  Serial.print("Connexion Wi-Fi");
  for (int i = 0; i < 40 && WiFi.status() != WL_CONNECTED; i++) {
    delay(250);
    Serial.print(".");
  }
  Serial.println(WiFi.status() == WL_CONNECTED ? " OK " + WiFi.localIP().toString()
                                               : " échec : envoi série seulement");
}

void loop() {
  static uint32_t dernier = 0;
  if (millis() - dernier < PERIODE_MS) return;
  dernier = millis();

  char paquet[160];
  int n = snprintf(paquet, sizeof(paquet), "MS1");
  for (int i = 0; i < 8; i++) {
    n += snprintf(paquet + n, sizeof(paquet) - n, " %lld", (long long)codeurs[i].getCount());
  }
  if (WiFi.status() == WL_CONNECTED) {
    udp.beginPacket(PC_IP, PC_PORT);
    udp.write((const uint8_t *)paquet, n);
    udp.endPacket();
  }
  static uint32_t dernierSerie = 0;
  if (millis() - dernierSerie > 100) {  // 10 fois par seconde pour les essais au moniteur série
    dernierSerie = millis();
    Serial.println(paquet);
  }
}
