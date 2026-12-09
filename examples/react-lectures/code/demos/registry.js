// Every stage the decks run live. Keys are the ids used in the blueprints ("mount").
import L7_1 from '../stages/l7-1-first-app/src/App';
import L7_2 from '../stages/l7-2-component/src/App';
import L7_3 from '../stages/l7-3-import-export/src/App';
import L7_4 from '../stages/l7-4-props/src/App';
import L8_1 from '../stages/l8-1-props/src/App';
import L8_2 from '../stages/l8-2-events/src/App';
import L8_3 from '../stages/l8-3-state/src/App';
import L8_4 from '../stages/l8-4-like/src/LikeButton';
import L8_5 from '../stages/l8-5-arrow/src/components/Counter';
import L8_6 from '../stages/l8-6-reducer/src/components/Counter';

export const lecture7 = { 'l7-1': L7_1, 'l7-2': L7_2, 'l7-3': L7_3, 'l7-4': L7_4 };
export const lecture8 = { 'l8-1': L8_1, 'l8-2': L8_2, 'l8-3': L8_3, 'l8-4': L8_4, 'l8-5': L8_5, 'l8-6': L8_6 };
export const all = { ...lecture7, ...lecture8 };
