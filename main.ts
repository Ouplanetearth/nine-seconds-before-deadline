import * as fs from 'node:fs';
import * as path from 'node:path';
import { fileURLToPath } from 'node:url';

function main() {
  const outputDir = process.env.MAKEFUN_OUTPUT_DIR ?? '/output';
  const postJsonPath = fileURLToPath(new URL('./POST.json', import.meta.url));

  console.log(`Validating and writing POST.json to ${outputDir}...`);

  try {
    if (!fs.existsSync(postJsonPath)) {
      console.error('Error: POST.json not found');
      process.exit(1);
    }

    const rawContent = fs.readFileSync(postJsonPath, 'utf8');
    let data: any;
    try {
      data = JSON.parse(rawContent);
    } catch (e) {
      console.error('Error: POST.json is not valid JSON');
      process.exit(1);
    }

    if (!data.url || typeof data.url !== 'string' || !data.url.startsWith('https://x.com/')) {
      console.error('Error: POST.json must contain a valid https://x.com/ status URL');
      process.exit(1);
    }

    console.log(`Validated URL: ${data.url}`);

    fs.mkdirSync(outputDir, { recursive: true });
    fs.writeFileSync(path.join(outputDir, 'POST.json'), rawContent, 'utf8');
    console.log('Successfully written POST.json to output directory');
  } catch (err) {
    console.error('Failed execution:', err);
    process.exit(1);
  }
}

main();
