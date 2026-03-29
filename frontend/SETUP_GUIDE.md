# Frontend Setup Guide

## Quick Start (5 minutes)

### 1. Navigate to Frontend Directory

```bash
cd frontend
```

### 2. Install Dependencies

```bash
npm install
```

### 3. Start Development Server

```bash
npm run dev
```

### 4. Open in Browser

Navigate to: **http://localhost:3000**

## What You'll See

The website includes the following sections:

### 🎯 Hero Section
- Eye-catching introduction
- Call-to-action buttons
- Feature highlights

### 🔄 10-Step Workflow
- Interactive pipeline visualization
- All 10 steps of the code review process
- Animated connections between steps
- Detailed descriptions for each step

### ⭐ Features Showcase
- 6 key features with icons
- Hover animations
- Color-coded gradients

### 📊 Interactive Dashboard
- Real-time metrics cards with animations
- Code quality score visualization
- Recent analyses table
- Progress bars for metrics

### 💡 Benefits Section
- 6 main benefits for teams
- Impact statistics
- Compelling use cases

### 🔗 Navigation
- Smooth scrolling navigation
- Fixed header
- CTA buttons

## Customization Guide

### 1. Change Company Name/Branding

Edit `src/components/Header.jsx`:
```javascript
<h1 className="text-xl font-bold gradient-text">Your Company Name</h1>
```

### 2. Update Hero Text

Edit `src/components/Hero.jsx`:
```javascript
// Change main heading
<motion.h1>Your Custom Headline</motion.h1>

// Change description
<motion.p>Your custom description</motion.p>
```

### 3. Modify Workflow Steps

Edit `src/components/WorkflowVisual.jsx` - update the `workflowSteps` array with your custom steps

### 4. Update Dashboard Metrics

Edit `src/components/Dashboard.jsx` - modify the `metrics` and `recentFiles` arrays

### 5. Customize Colors

Edit `tailwind.config.js`:
```javascript
colors: {
  purple: {
    400: '#your-color',
    500: '#your-color',
    // ...
  },
}
```

### 6. Add Your Logo

Place your logo in `public/` and import it:
```javascript
import Image from 'next/image';
<Image src="/logo.png" alt="Logo" width={40} height={40} />
```

## Environment Variables

Create `.env.local` file:

```env
# Add any API endpoints or external service URLs
NEXT_PUBLIC_API_URL=http://localhost:5000
NEXT_PUBLIC_GITHUB_REPO=https://github.com/your-org/ai-pr-reviewer
```

## Building for Production

```bash
# Build the application
npm run build

# Test production build locally
npm start
```

## Deployment Options

### Option 1: Vercel (Recommended)

```bash
# Install Vercel CLI
npm i -g vercel

# Deploy
vercel
```

### Option 2: Docker

```bash
# Build Docker image
docker build -t ai-code-review-frontend .

# Run container
docker run -p 3000:3000 ai-code-review-frontend
```

### Option 3: Traditional Hosting (AWS, Azure, GCP)

```bash
# Build static files
npm run build

# Deploy the .next directory and public folder
```

## Performance Tips

1. **Image Optimization**: Use Next.js Image component for auto-optimization
2. **Code Splitting**: Components are automatically code-split
3. **CSS Optimization**: Tailwind CSS purges unused styles
4. **Caching**: Static assets are cached with long-term caching headers

## Browser Support

- Chrome 90+
- Firefox 88+
- Safari 14+
- Edge 90+

## Troubleshooting

### Issue: Port 3000 already in use

```bash
# Use different port
npm run dev -- -p 3001
```

### Issue: Modules not found

```bash
# Clear node_modules and reinstall
rm -rf node_modules
npm install
```

### Issue: Styling not applying

```bash
# Rebuild Tailwind CSS
npm run build
```

## Features Included

✅ Dark mode (black & purple theme)
✅ Responsive design
✅ Smooth animations (Framer Motion)
✅ Interactive components
✅ Modern UI/UX
✅ SEO optimized
✅ Performance optimized
✅ Accessibility ready

## Next Steps

1. **Customize branding** - Update colors, logos, company name
2. **Add content** - Update descriptions and features
3. **Connect backend** - Integrate with your Python API
4. **Analytics** - Add Google Analytics or similar
5. **Deployment** - Deploy to Vercel or your preferred host

## Support & Resources

- [Next.js Documentation](https://nextjs.org/docs)
- [Framer Motion](https://www.framer.com/motion/)
- [Tailwind CSS](https://tailwindcss.com/docs)
- [Lucide Icons](https://lucide.dev/)

## Need Help?

Check the component files in `src/components/` for inline comments and examples of how to customize each section.
