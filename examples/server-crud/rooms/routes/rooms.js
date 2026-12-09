const express = require('express');
const roomsController = require('../controllers/rooms');
const router = express.Router();

router.get('/', roomsController.getAllRooms);
router.post('/', roomsController.addRoom);
router.get('/:id', roomsController.getRoomById);
router.put('/:id', roomsController.updateRoom);
router.delete('/:id', roomsController.deleteRoom);

module.exports = router;
