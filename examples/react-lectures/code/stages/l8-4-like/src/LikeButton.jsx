import { useState } from 'react';

export default function LikeButton() {
  const [liked, setLiked] = useState(false);
  function handleClick() {
    setLiked(true);
  }
  return (
    <button onClick={handleClick}>
      {liked ? "Liked" : "Like"}
    </button>
  );
}
