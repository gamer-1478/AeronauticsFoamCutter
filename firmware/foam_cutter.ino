/*
 * 4-Axis CNC Foam Cutter Firmware
 * Based directly on the working stepper_sweep.ino code
 * 
 * Pin Connections:
 * Motor 1 (X): 13, 12, A0, A1
 * Motor 2 (Y): 11, 10, 9, 8
 * Motor 3 (Z): 7, 6, 5, 4
 * Motor 4 (A): A2, A3, A4, A5
 * 
 * Commands (send via Serial at 9600 baud):
 * X100    - Move motor 1 by 100 steps (negative for reverse)
 * Y100    - Move motor 2 by 100 steps
 * Z100    - Move motor 3 by 100 steps
 * A100    - Move motor 4 by 100 steps
 * M100    - Move ALL motors by 100 steps simultaneously
 * S10     - Set step delay to 10ms (higher = slower)
 * H       - Home (reset positions to 0)
 * P       - Print current positions
 * T       - Test all motors (100 steps each direction)
 */

// Motor pin definitions - EXACTLY like sweep code
const int motor1Pins[4] = {13, 12, A0, A1};
const int motor2Pins[4] = {11, 10, 9, 8};
const int motor3Pins[4] = {7, 6, 5, 4};
const int motor4Pins[4] = {A2, A3, A4, A5};

// Array of all motor pin arrays for easy iteration
const int* allMotors[4] = {motor1Pins, motor2Pins, motor3Pins, motor4Pins};

// Half-step sequence - EXACTLY like sweep code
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

// Current step position for each motor (0-7 for sequence)
int stepIndex[4] = {0, 0, 0, 0};

// Position tracking in steps
long position[4] = {0, 0, 0, 0};

// Step delay in milliseconds (higher = slower, good for foam cutting)
int stepDelay = 2;

void setup() {
  // Initialize all motor pins as outputs - EXACTLY like sweep code
  for (int motor = 0; motor < 4; motor++) {
    for (int pin = 0; pin < 4; pin++) {
      pinMode(allMotors[motor][pin], OUTPUT);
      digitalWrite(allMotors[motor][pin], LOW);
    }
  }
  
  // Use same baud rate as sweep code
  Serial.begin(9600);
  Serial.println("FOAM_CUTTER_READY");
  Serial.println("Commands: X Y Z A M (steps), S (delay), H (home), P (pos), T (test)");
}

void loop() {
  if (Serial.available()) {
    char cmd = Serial.read();
    int value = Serial.parseInt();
    
    switch (cmd) {
      case 'X':
      case 'x':
        moveMotor(0, value);
        Serial.print("X moved ");
        Serial.println(value);
        break;
        
      case 'Y':
      case 'y':
        moveMotor(1, value);
        Serial.print("Y moved ");
        Serial.println(value);
        break;
        
      case 'Z':
      case 'z':
        moveMotor(2, value);
        Serial.print("Z moved ");
        Serial.println(value);
        break;
        
      case 'A':
      case 'a':
        moveMotor(3, value);
        Serial.print("A moved ");
        Serial.println(value);
        break;
        
      case 'M':
      case 'm':
        // M x,y,z,a - Move all motors to absolute positions
        {
          int x = value;
          int y = Serial.parseInt();
          int z = Serial.parseInt();
          int a = Serial.parseInt();
          moveToPosition(x, y, z, a);
        }
        break;
        
      case 'S':
      case 's':
        stepDelay = value;
        Serial.print("Step delay set to ");
        Serial.print(stepDelay);
        Serial.println("ms");
        break;
        
      case 'H':
      case 'h':
        for (int i = 0; i < 4; i++) position[i] = 0;
        Serial.println("Homed");
        break;
        
      case 'P':
      case 'p':
        Serial.print("Pos: X=");
        Serial.print(position[0]);
        Serial.print(" Y=");
        Serial.print(position[1]);
        Serial.print(" Z=");
        Serial.print(position[2]);
        Serial.print(" A=");
        Serial.println(position[3]);
        break;
        
      case 'T':
      case 't':
        testMotors();
        break;
        
      case '\n':
      case '\r':
        // Ignore newlines
        break;
        
      default:
        break;
    }
  }
}

// Move a single motor by given number of steps
void moveMotor(int motor, int steps) {
  int direction = (steps > 0) ? 1 : -1;
  steps = abs(steps);
  
  for (int i = 0; i < steps; i++) {
    stepOneMotor(motor, direction);
    delay(stepDelay);
  }
}

// Move all motors simultaneously by given number of steps
void moveAllMotors(int steps) {
  int direction = (steps > 0) ? 1 : -1;
  steps = abs(steps);
  
  for (int i = 0; i < steps; i++) {
    stepAllMotors(direction);
    delay(stepDelay);
  }
}

// Move all 4 motors to absolute positions using linear interpolation (Bresenham-style)
void moveToPosition(int targetX, int targetY, int targetZ, int targetA) {
  // Calculate deltas
  int dx = targetX - position[0];
  int dy = targetY - position[1];
  int dz = targetZ - position[2];
  int da = targetA - position[3];
  
  // Determine directions
  int dirX = (dx > 0) ? 1 : (dx < 0) ? -1 : 0;
  int dirY = (dy > 0) ? 1 : (dy < 0) ? -1 : 0;
  int dirZ = (dz > 0) ? 1 : (dz < 0) ? -1 : 0;
  int dirA = (da > 0) ? 1 : (da < 0) ? -1 : 0;
  
  // Absolute values
  dx = abs(dx);
  dy = abs(dy);
  dz = abs(dz);
  da = abs(da);
  
  // Find the axis that needs the most steps
  int maxSteps = max(max(dx, dy), max(dz, da));
  
  if (maxSteps == 0) return;
  
  // Bresenham-style error accumulators
  int errX = maxSteps / 2;
  int errY = maxSteps / 2;
  int errZ = maxSteps / 2;
  int errA = maxSteps / 2;
  
  for (int i = 0; i < maxSteps; i++) {
    // Check each axis and step if needed
    errX -= dx;
    if (errX < 0) {
      stepOneMotor(0, dirX);
      errX += maxSteps;
    }
    
    errY -= dy;
    if (errY < 0) {
      stepOneMotor(1, dirY);
      errY += maxSteps;
    }
    
    errZ -= dz;
    if (errZ < 0) {
      stepOneMotor(2, dirZ);
      errZ += maxSteps;
    }
    
    errA -= da;
    if (errA < 0) {
      stepOneMotor(3, dirA);
      errA += maxSteps;
    }
    
    delay(stepDelay);
  }
  
  Serial.print("OK ");
  Serial.print(position[0]); Serial.print(",");
  Serial.print(position[1]); Serial.print(",");
  Serial.print(position[2]); Serial.print(",");
  Serial.println(position[3]);
}

// Step one motor - based on sweep code's stepAllMotors
void stepOneMotor(int motor, int direction) {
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
  
  // Track position
  position[motor] += direction;
}

// Step all motors simultaneously - EXACTLY from sweep code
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
    
    position[motor] += direction;
  }
}

// Test all motors
void testMotors() {
  Serial.println("Testing motors...");
  
  Serial.println("Motor 1 (X) forward...");
  moveMotor(0, 100);
  delay(200);
  
  Serial.println("Motor 2 (Y) forward...");
  moveMotor(1, 100);
  delay(200);
  
  Serial.println("Motor 3 (Z) forward...");
  moveMotor(2, 100);
  delay(200);
  
  Serial.println("Motor 4 (A) forward...");
  moveMotor(3, 100);
  delay(200);
  
  Serial.println("All motors reverse...");
  moveAllMotors(-100);
  
  Serial.println("Test complete!");
}

// Release all motor coils (save power)
void releaseAllMotors() {
  for (int motor = 0; motor < 4; motor++) {
    for (int pin = 0; pin < 4; pin++) {
      digitalWrite(allMotors[motor][pin], LOW);
    }
  }
}
