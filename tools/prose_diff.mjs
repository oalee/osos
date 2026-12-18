import { proseRows } from '../editor/src/prose-diff.mjs';
import { readFileSync } from 'node:fs';

process.stdout.write(JSON.stringify(proseRows(...JSON.parse(readFileSync(0, 'utf8')))));
