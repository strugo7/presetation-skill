const Product = require('../models/products');
exports.getProducts = async (req, res) => {
  try {
    const category = req.query.category;
    if (category !== undefined && typeof category !== 'string')
      return res.status(400).json({message: 'Invalid category'});
    const products = category === undefined
      ? await Product.getAll() : await Product.getByCategory(category);
    res.status(200).json(products);
  } catch (error) {
    console.error(error);
    res.status(500).json({message: 'Database error'});
  }
};
exports.getProductById = async (req, res) => {
  const id = Number(req.params.id);
  if (!Number.isInteger(id) || id <= 0)
    return res.status(400).json({message: 'Invalid id'});
  try {
    const product = await Product.getById(id);
    if (!product) return res.status(404).json({message: 'Not found'});
    res.status(200).json(product);
  } catch (error) {
    console.error(error);
    res.status(500).json({message: 'Database error'});
  }
};
exports.addProduct = async (req, res) => {
  const {name, price, category} = req.body || {};
  if (typeof name !== 'string' || !name.trim() || name.length > 100 ||
      typeof price !== 'number' || !Number.isFinite(price) || price < 0 || price > 99999999.99 ||
      typeof category !== 'string' || !category.trim() || category.length > 50)
    return res.status(400).json({message: 'Invalid data'});
  try {
    const product = new Product(name, price, category);
    const result = await product.save();
    res.status(201).json({insertedId: result.insertId});
  } catch (error) {
    console.error(error);
    res.status(500).json({message: 'Database error'});
  }
};
exports.updateProduct = async (req, res) => {
  const id = Number(req.params.id);
  const {name, price, category} = req.body || {};
  if (!Number.isInteger(id) || id <= 0 ||
      typeof name !== 'string' || !name.trim() || name.length > 100 ||
      typeof price !== 'number' || !Number.isFinite(price) || price < 0 || price > 99999999.99 ||
      typeof category !== 'string' || !category.trim() || category.length > 50)
    return res.status(400).json({message: 'Invalid data'});
  try {
    const result = await Product.update(id, name, price, category);
    if (result.affectedRows === 0) return res.status(404).json({message: 'Not found'});
    res.status(200).json({message: 'Product updated'});
  } catch (error) {
    console.error(error);
    res.status(500).json({message: 'Database error'});
  }
};
exports.deleteProduct = async (req, res) => {
  const id = Number(req.params.id);
  if (!Number.isInteger(id) || id <= 0)
    return res.status(400).json({message: 'Invalid id'});
  try {
    const result = await Product.delete(id);
    if (result.affectedRows === 0) return res.status(404).json({message: 'Not found'});
    res.status(204).end();
  } catch (error) {
    console.error(error);
    res.status(500).json({message: 'Database error'});
  }
};
