/*
 * 4 Stepper Motor Sweep
 * Sweeps all 4 motors forward and backward simultaneously
 * 
 * Pin Connections:
 * Motor 1: 13->IN1, 12->IN2, A0->IN3, A1->IN4
 * Motor 2: 11->IN1, 10->IN2, 9->IN3, 8->IN4
 * Motor 3: 7->IN1, 6->IN2, 5->IN3, 4->IN4
 * Motor 4: A2->IN1, A3->IN2, A4->IN3, A5->IN4
 */

// Motor pin definitions
const int motor1Pins[4] = {13, 12, A0, A1};
const int motor2Pins[4] = {11, 10, 9, 8};
const int motor3Pins[4] = {7, 6, 5, 4};
const int motor4Pins[4] = {A2, A3, A4, A5};

// Array of all motor pin arrays for easy iteration
const int* allMotors[4] = {motor1Pins, motor2Pins, motor3Pins, motor4Pins};

// Half-step sequence for smoother operation (8 steps)
const int stepSequence[8][4] = {
  {1, 0, 0, 0},
  {1, 1, 0, 0},
  {0, 1, 0, 0},
  {0, 1, 1, 0},
  {0, 0, 1, 0},
  {0, 0, 1, 1},
  {0, 0, 0, 1},
  {1, 0, 0, 1}
};

// Current step position for each motor
int stepIndex[4] = {0, 0, 0, 0};

// Configuration
const int stepsPerRevolution = 4096;  // For 28BYJ-48 with half-stepping
const int sweepSteps = 512;           // Steps for each sweep direction
const int stepDelay = 1;              // Delay between steps (ms)

void setup() {
  // Initialize all motor pins as outputs
  for (int motor = 0; motor < 4; motor++) {
    for (int pin = 0; pin < 4; pin++) {
      pinMode(allMotors[motor][pin], OUTPUT);
      digitalWrite(allMotors[motor][pin], LOW);
    }
  }
  
  Serial.begin(9600);
  Serial.println("4 Stepper Motor Sweep Started");
}

void loop() {
  // Sweep forward
  Serial.println("Sweeping forward...");
  for (int i = 0; i < sweepSteps; i++) {
    stepAllMotors(1);  // Direction: forward
    delay(stepDelay);
  }
  
  delay(500);  // Pause at end
  
  // Sweep backward
  Serial.println("Sweeping backward...");
  for (int i = 0; i < sweepSteps; i++) {
    stepAllMotors(-1);  // Direction: backward
    delay(stepDelay);
  }
  
  delay(500);  // Pause at end
}

// Step all motors simultaneously in the given direction
void stepAllMotors(int direction) {
  for (int motor = 0; motor < 4; motor++) {
    // Update step index
    stepIndex[motor] += direction;
    
    // Wrap around
    if (stepIndex[motor] >= 8) {
      stepIndex[motor] = 0;
    } else if (stepIndex[motor] < 0) {
      stepIndex[motor] = 7;
    }
    
    // Apply the step sequence to this motor
    for (int pin = 0; pin < 4; pin++) {
      digitalWrite(allMotors[motor][pin], stepSequence[stepIndex[motor]][pin]);
    }
  }
}

// Turn off all motor coils (to save power when idle)
void releaseAllMotors() {
  for (int motor = 0; motor < 4; motor++) {
    for (int pin = 0; pin < 4; pin++) {
      digitalWrite(allMotors[motor][pin], LOW);
    }
  }
}
