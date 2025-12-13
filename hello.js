// Multiplication table of 7

// Using for loop
console.log("Table of 7 (for loop):");
for (let i = 1; i <= 10; i++) {
  console.log(`7 x ${i} = ${7 * i}`);
}

// Using while loop
console.log("\nTable of 7 (while loop):");
let j = 1;
while (j <= 10) {
  console.log(`7 x ${j} = ${7 * j}`);
  j++;
}

// Using for...of (with array of numbers)
console.log("\nTable of 7 (for...of loop):");
let numbers = [1,2,3,4,5,6,7,8,9,10];
for (let n of numbers) {
  console.log(`7 x ${n} = ${7 * n}`);
}
