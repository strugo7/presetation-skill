const express = require('express');
const roomRoutes = require('./routes/rooms');

const app = express();

// Middleware: runs before the routes.
app.use((req, res, next) => {
  console.log(`${req.method} ${req.url}`);
  next(); // Continue to the next middleware or matching route.
});

app.use(express.json());

app.use('/api/rooms', roomRoutes);

app.listen(3000, () => {
  console.log('Server is running at http://localhost:3000');
});
