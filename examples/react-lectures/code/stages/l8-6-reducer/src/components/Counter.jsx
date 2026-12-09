import { useReducer } from 'react';

function reducer(state, action) {
  if (action.type === "increment") return state + 1;
  if (action.type === "decrement") return state - 1;
  return state;
}

export default function Counter() {
  const [count, dispatch] = useReducer(reducer, 0);

  return (
    <div>
      <p>Count: {count}</p>
      <button onClick={() => dispatch({ type: "increment" })}>Add</button>
      <button onClick={() => dispatch({ type: "decrement" })}>Remove</button>
    </div>
  );
}
