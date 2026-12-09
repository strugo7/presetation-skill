const Room = require('../models/rooms');

exports.getAllRooms = async (req, res) => {
  try {
    const rawCapacity = req.query.capacity;
    const capacity = Number(rawCapacity);
    if (rawCapacity !== undefined &&
        (typeof rawCapacity !== 'string' || !Number.isInteger(capacity) || capacity <= 0)) {
      return res.status(400).json({message: 'Invalid capacity'});
    }
    const rooms = rawCapacity === undefined
      ? await Room.getAll()
      : await Room.getByCapacity(capacity);
    res.status(200).json(rooms);
  } catch (error) {
    console.error(error);
    res.status(500).json({message: 'Database error'});
  }
};

exports.getRoomById = async (req, res) => {
  const id = Number(req.params.id);
  if (!Number.isInteger(id) || id <= 0)
    return res.status(400).json({message: 'Invalid id'});
  try {
    const room = await Room.getById(id);
    if (!room)
      return res.status(404).json({message: 'Not found'});
    res.status(200).json(room);
  } catch (error) {
    console.error(error);
    res.status(500).json({message: 'Database error'});
  }
};

exports.addRoom = async (req, res) => {
  const {name, capacity} = req.body || {};
  if (typeof name !== 'string' || !name.trim() || name.length > 100 ||
      !Number.isInteger(capacity) || capacity <= 0)
    return res.status(400).json({message: 'Invalid data'});
  try {
    const room = new Room(name, capacity);
    const result = await room.save();
    res.status(201).json({insertedId: result.insertId});
  } catch (error) {
    console.error(error);
    res.status(500).json({message: 'Database error'});
  }
};

exports.updateRoom = async (req, res) => {
  const id = Number(req.params.id);
  const {name, capacity} = req.body || {};
  if (!Number.isInteger(id) || id <= 0 ||
      typeof name !== 'string' || !name.trim() || name.length > 100 ||
      !Number.isInteger(capacity) || capacity <= 0)
    return res.status(400).json({message: 'Invalid data'});
  try {
    const result = await Room.update(id, name, capacity);
    if (result.affectedRows === 0)
      return res.status(404).json({message: 'Not found'});
    res.status(200).json({message: 'Room updated'});
  } catch (error) {
    console.error(error);
    res.status(500).json({message: 'Database error'});
  }
};

exports.deleteRoom = async (req, res) => {
  const id = Number(req.params.id);
  if (!Number.isInteger(id) || id <= 0)
    return res.status(400).json({message: 'Invalid id'});
  try {
    const result = await Room.delete(id);
    if (result.affectedRows === 0)
      return res.status(404).json({message: 'Not found'});
    res.status(204).end();
  } catch (error) {
    console.error(error);
    res.status(500).json({message: 'Database error'});
  }
};
