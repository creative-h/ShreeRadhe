/**
 * HandwritingTrailCanvas - Interactive Pen-Trail Animation Engine
 * Renders smooth handwriting with glowing trail effects using HTML5 Canvas
 */

class HandwritingTrailCanvas {
    constructor(canvasId, options = {}) {
        this.canvas = document.getElementById(canvasId);
        if (!this.canvas) {
            console.error(`Canvas with id "${canvasId}" not found`);
            return;
        }

        this.ctx = this.canvas.getContext('2d');
        
        // Configuration
        this.config = {
            trailEffect: options.trailEffect || 'meditation', // off, ink, glow, sparkle, meditation
            trailLength: options.trailLength || 30,
            trailIntensity: options.trailIntensity || 0.7,
            glowAmount: options.glowAmount || 20,
            writingSpeed: options.writingSpeed || 1.0,
            fontSize: options.fontSize || 48,
            strokeWidth: options.strokeWidth || 3,
            strokeStyle: options.strokeStyle || '#2C3E50',
            backgroundColor: options.backgroundColor || '#F8F9FA',
            penTipStyle: options.penTipStyle || 'softGlow', // inkDot, softGlow, lightParticle, lotusSpark, goldenSpark, none
            ...options
        };

        // Animation state
        this.isAnimating = false;
        this.animationId = null;
        this.currentPath = null;
        this.currentProgress = 0;
        this.trailPoints = [];
        this.permanentInk = [];
        this.particles = [];
        this.lastFrameTime = 0;
        this.fps = 0;

        // Debug mode
        this.debugMode = false;
        this.showPathDebugging = false;

        // Initialize
        this.resize();
        this.setupEventListeners();
    }

    resize() {
        const rect = this.canvas.getBoundingClientRect();
        const dpr = window.devicePixelRatio || 1;
        
        this.canvas.width = rect.width * dpr;
        this.canvas.height = rect.height * dpr;
        this.canvas.style.width = `${rect.width}px`;
        this.canvas.style.height = `${rect.height}px`;
        
        this.ctx.scale(dpr, dpr);
        this.width = rect.width;
        this.height = rect.height;

        if (this.debugMode) {
            console.log(`Canvas resized: ${this.width}x${this.height} (DPR: ${dpr})`);
        }
    }

    setupEventListeners() {
        window.addEventListener('resize', () => this.resize());
    }

    /**
     * Generate path data for text
     * Uses font glyph outlines as fallback when custom paths not available
     */
    generateTextPath(text, language = 'english') {
        // For now, use simplified path generation based on character positions
        // In production, this would use custom stroke paths or font glyph extraction
        const paths = [];
        const startX = 50;
        const startY = this.height / 2;
        const charSpacing = this.config.fontSize * 0.8;

        for (let i = 0; i < text.length; i++) {
            const char = text[i];
            const charPath = this.generateCharacterPath(
                char,
                startX + i * charSpacing,
                startY,
                language
            );
            paths.push(charPath);
        }

        return this.mergePaths(paths);
    }

    generateCharacterPath(char, x, y, language) {
        // Simplified character path generation
        // In production, this would use actual font glyph data or custom stroke paths
        const size = this.config.fontSize;
        const points = [];

        // Generate a simple curve that roughly resembles the character
        // This is a placeholder - real implementation needs font glyph data
        if (language === 'hindi') {
            // Devanagari-style path
            points.push({x: x, y: y - size/2});
            points.push({x: x + size/4, y: y});
            points.push({x: x + size/2, y: y - size/2});
            points.push({x: x + size*0.75, y: y});
            points.push({x: x + size, y: y - size/2});
        } else {
            // Latin-style path
            points.push({x: x, y: y});
            points.push({x: x + size/4, y: y - size/2});
            points.push({x: x + size/2, y: y});
            points.push({x: x + size*0.75, y: y - size/2});
            points.push({x: x + size, y: y});
        }

        return this.interpolatePath(points);
    }

    /**
     * Interpolate path points for smooth movement using Catmull-Rom spline
     */
    interpolatePath(points, tension = 0.5) {
        if (points.length < 2) return points;

        const interpolated = [];
        const segments = 20; // Points per segment

        for (let i = 0; i < points.length - 1; i++) {
            const p0 = points[Math.max(0, i - 1)];
            const p1 = points[i];
            const p2 = points[Math.min(points.length - 1, i + 1)];
            const p3 = points[Math.min(points.length - 1, i + 2)];

            for (let t = 0; t < segments; t++) {
                const st = t / segments;
                const point = this.catmullRom(p0, p1, p2, p3, st, tension);
                interpolated.push(point);
            }
        }

        interpolated.push(points[points.length - 1]);
        return interpolated;
    }

    catmullRom(p0, p1, p2, p3, t, tension) {
        const t2 = t * t;
        const t3 = t2 * t;

        const v0 = (p2.x - p0.x) * tension;
        const v1 = (p3.x - p1.x) * tension;
        const x = (2 * p1.x - 2 * p2.x + v0 + v1) * t3 +
                  (-3 * p1.x + 3 * p2.x - 2 * v0 - v1) * t2 +
                  v0 * t + p1.x;

        const v0y = (p2.y - p0.y) * tension;
        const v1y = (p3.y - p1.y) * tension;
        const y = (2 * p1.y - 2 * p2.y + v0y + v1y) * t3 +
                  (-3 * p1.y + 3 * p2.y - 2 * v0y - v1y) * t2 +
                  v0y * t + p1.y;

        return {x, y};
    }

    mergePaths(paths) {
        // Merge multiple character paths into one continuous path
        return paths.flat();
    }

    /**
     * Start animation for given text
     */
    animateText(text, language = 'english', mode = 'single') {
        // Clear previous animation
        this.stopAnimation();

        // Generate path
        this.currentPath = this.generateTextPath(text, language);
        this.currentProgress = 0;
        this.trailPoints = [];

        // For single mode, fade previous ink
        if (mode === 'single') {
            this.permanentInk = [];
        }

        this.isAnimating = true;
        this.lastFrameTime = performance.now();
        this.animate();

        if (this.debugMode) {
            console.log(`Animation started: "${text}" (${language}), path length: ${this.currentPath.length}`);
        }
    }

    animate(timestamp = 0) {
        if (!this.isAnimating) return;

        // Calculate delta time
        const deltaTime = timestamp - this.lastFrameTime;
        this.lastFrameTime = timestamp;
        this.fps = deltaTime > 0 ? Math.round(1000 / deltaTime) : 60;

        // Update progress
        const speed = this.config.writingSpeed * 2; // Base speed
        this.currentProgress += speed;

        if (this.currentProgress >= this.currentPath.length) {
            // Animation complete
            this.currentProgress = this.currentPath.length - 1;
            this.completeAnimation();
            return;
        }

        // Get current pen position
        const currentPoint = this.currentPath[Math.floor(this.currentProgress)];

        // Add to trail
        this.trailPoints.push({
            x: currentPoint.x,
            y: currentPoint.y,
            age: 0
        });

        // Limit trail length
        const maxTrailLength = this.config.trailLength;
        if (this.trailPoints.length > maxTrailLength) {
            this.trailPoints.shift();
        }

        // Age trail points
        this.trailPoints.forEach(point => {
            point.age += 1;
        });

        // Add to permanent ink
        if (this.permanentInk.length === 0 || this.distance(this.permanentInk[this.permanentInk.length - 1], currentPoint) > 2) {
            this.permanentInk.push({...currentPoint});
        }

        // Emit particles for meditation effect
        if (this.config.trailEffect === 'meditation' || this.config.trailEffect === 'sparkle') {
            this.emitParticle(currentPoint.x, currentPoint.y);
        }

        // Render
        this.render();

        // Continue animation
        this.animationId = requestAnimationFrame((t) => this.animate(t));
    }

    completeAnimation() {
        this.isAnimating = false;
        this.trailPoints = [];
        this.render(); // Final render

        if (this.debugMode) {
            console.log('Animation complete');
        }

        // Dispatch completion event
        this.canvas.dispatchEvent(new CustomEvent('animationComplete', {
            detail: { text: this.currentPath }
        }));
    }

    stopAnimation() {
        this.isAnimating = false;
        if (this.animationId) {
            cancelAnimationFrame(this.animationId);
            this.animationId = null;
        }
        this.trailPoints = [];
    }

    /**
     * Emit particle for trail effects
     */
    emitParticle(x, y) {
        if (Math.random() > 0.3) return; // Limit particle emission

        this.particles.push({
            x: x + (Math.random() - 0.5) * 10,
            y: y + (Math.random() - 0.5) * 10,
            vx: (Math.random() - 0.5) * 0.5,
            vy: (Math.random() - 0.5) * 0.5,
            life: 1.0,
            decay: 0.02 + Math.random() * 0.02,
            size: 2 + Math.random() * 3
        });

        // Limit particles
        if (this.particles.length > 50) {
            this.particles.shift();
        }
    }

    updateParticles() {
        this.particles = this.particles.filter(p => {
            p.x += p.vx;
            p.y += p.vy;
            p.life -= p.decay;
            return p.life > 0;
        });
    }

    /**
     * Main render method - draws all three layers
     */
    render() {
        // Clear canvas
        this.ctx.fillStyle = this.config.backgroundColor;
        this.ctx.fillRect(0, 0, this.width, this.height);

        // Debug: show full path
        if (this.showPathDebugging && this.currentPath) {
            this.ctx.strokeStyle = 'rgba(200, 200, 200, 0.3)';
            this.ctx.lineWidth = 1;
            this.ctx.beginPath();
            this.currentPath.forEach((point, i) => {
                if (i === 0) this.ctx.moveTo(point.x, point.y);
                else this.ctx.lineTo(point.x, point.y);
            });
            this.ctx.stroke();
        }

        // Layer 1: Permanent Ink
        this.renderPermanentInk();

        // Layer 2: Active Trail
        this.renderTrail();

        // Layer 3: Particles
        this.updateParticles();
        this.renderParticles();

        // Layer 4: Pen Tip
        if (this.isAnimating && this.config.penTipStyle !== 'none') {
            const currentPoint = this.currentPath[Math.floor(this.currentProgress)];
            this.renderPenTip(currentPoint.x, currentPoint.y);
        }

        // Debug overlay
        if (this.debugMode) {
            this.renderDebugInfo();
        }
    }

    renderPermanentInk() {
        if (this.permanentInk.length < 2) return;

        this.ctx.strokeStyle = this.config.strokeStyle;
        this.ctx.lineWidth = this.config.strokeWidth;
        this.ctx.lineCap = 'round';
        this.ctx.lineJoin = 'round';
        this.ctx.shadowBlur = 0;

        this.ctx.beginPath();
        this.permanentInk.forEach((point, i) => {
            if (i === 0) this.ctx.moveTo(point.x, point.y);
            else this.ctx.lineTo(point.x, point.y);
        });
        this.ctx.stroke();
    }

    renderTrail() {
        if (this.trailPoints.length < 2) return;

        const effect = this.config.trailEffect;
        if (effect === 'off') return;

        this.ctx.lineCap = 'round';
        this.ctx.lineJoin = 'round';

        for (let i = 0; i < this.trailPoints.length - 1; i++) {
            const point = this.trailPoints[i];
            const nextPoint = this.trailPoints[i + 1];
            const ageRatio = point.age / this.config.trailLength;
            const opacity = (1 - ageRatio) * this.config.trailIntensity;

            this.ctx.beginPath();
            this.ctx.moveTo(point.x, point.y);
            this.ctx.lineTo(nextPoint.x, nextPoint.y);

            if (effect === 'ink') {
                this.ctx.strokeStyle = this.config.strokeStyle;
                this.ctx.globalAlpha = opacity;
                this.ctx.lineWidth = this.config.strokeWidth * (1 - ageRatio * 0.5);
                this.ctx.shadowBlur = 0;
            } else if (effect === 'glow') {
                this.ctx.strokeStyle = this.config.strokeStyle;
                this.ctx.globalAlpha = opacity;
                this.ctx.lineWidth = this.config.strokeWidth;
                this.ctx.shadowColor = this.config.strokeStyle;
                this.ctx.shadowBlur = this.config.glowAmount * opacity;
            } else if (effect === 'sparkle' || effect === 'meditation') {
                this.ctx.strokeStyle = '#FFD700'; // Gold
                this.ctx.globalAlpha = opacity * 0.5;
                this.ctx.lineWidth = this.config.strokeWidth * 0.5;
                this.ctx.shadowColor = '#FFD700';
                this.ctx.shadowBlur = this.config.glowAmount * opacity;
            }

            this.ctx.stroke();
        }

        this.ctx.globalAlpha = 1;
        this.ctx.shadowBlur = 0;
    }

    renderParticles() {
        if (this.particles.length === 0) return;

        this.particles.forEach(p => {
            const effect = this.config.trailEffect;
            
            if (effect === 'meditation') {
                this.ctx.fillStyle = `rgba(255, 215, 0, ${p.life * 0.3})`;
                this.ctx.shadowColor = '#FFD700';
                this.ctx.shadowBlur = 10;
            } else if (effect === 'sparkle') {
                this.ctx.fillStyle = `rgba(255, 255, 255, ${p.life * 0.5})`;
                this.ctx.shadowColor = '#FFFFFF';
                this.ctx.shadowBlur = 5;
            } else {
                this.ctx.fillStyle = `rgba(44, 62, 80, ${p.life * 0.2})`;
                this.ctx.shadowBlur = 0;
            }

            this.ctx.beginPath();
            this.ctx.arc(p.x, p.y, p.size * p.life, 0, Math.PI * 2);
            this.ctx.fill();
        });

        this.ctx.shadowBlur = 0;
    }

    renderPenTip(x, y) {
        const style = this.config.penTipStyle;
        const size = 4;

        if (style === 'inkDot') {
            this.ctx.fillStyle = this.config.strokeStyle;
            this.ctx.beginPath();
            this.ctx.arc(x, y, size, 0, Math.PI * 2);
            this.ctx.fill();
        } else if (style === 'softGlow') {
            const gradient = this.ctx.createRadialGradient(x, y, 0, x, y, size * 3);
            gradient.addColorStop(0, 'rgba(255, 215, 0, 0.8)');
            gradient.addColorStop(1, 'rgba(255, 215, 0, 0)');
            this.ctx.fillStyle = gradient;
            this.ctx.beginPath();
            this.ctx.arc(x, y, size * 3, 0, Math.PI * 2);
            this.ctx.fill();
        } else if (style === 'lightParticle') {
            this.ctx.fillStyle = '#FFFFFF';
            this.ctx.shadowColor = '#FFFFFF';
            this.ctx.shadowBlur = 10;
            this.ctx.beginPath();
            this.ctx.arc(x, y, size * 0.5, 0, Math.PI * 2);
            this.ctx.fill();
            this.ctx.shadowBlur = 0;
        } else if (style === 'lotusSpark') {
            this.ctx.fillStyle = '#FF69B4';
            this.ctx.shadowColor = '#FF69B4';
            this.ctx.shadowBlur = 15;
            this.ctx.beginPath();
            this.ctx.arc(x, y, size * 0.8, 0, Math.PI * 2);
            this.ctx.fill();
            this.ctx.shadowBlur = 0;
        } else if (style === 'goldenSpark') {
            this.ctx.fillStyle = '#FFD700';
            this.ctx.shadowColor = '#FFD700';
            this.ctx.shadowBlur = 20;
            this.ctx.beginPath();
            this.ctx.arc(x, y, size, 0, Math.PI * 2);
            this.ctx.fill();
            this.ctx.shadowBlur = 0;
        }
    }

    renderDebugInfo() {
        const info = [
            `Canvas: ${this.width}x${this.height}`,
            `DPR: ${window.devicePixelRatio || 1}`,
            `FPS: ${this.fps}`,
            `Path points: ${this.currentPath ? this.currentPath.length : 0}`,
            `Progress: ${this.currentProgress.toFixed(1)}`,
            `Trail points: ${this.trailPoints.length}`,
            `Particles: ${this.particles.length}`,
            `Effect: ${this.config.trailEffect}`
        ];

        this.ctx.fillStyle = 'rgba(0, 0, 0, 0.7)';
        this.ctx.fillRect(10, 10, 200, info.length * 20 + 10);

        this.ctx.fillStyle = '#00FF00';
        this.ctx.font = '12px monospace';
        info.forEach((text, i) => {
            this.ctx.fillText(text, 20, 25 + i * 20);
        });

        // Show current pen position
        if (this.isAnimating && this.currentPath) {
            const point = this.currentPath[Math.floor(this.currentProgress)];
            this.ctx.fillStyle = '#FF0000';
            this.ctx.beginPath();
            this.ctx.arc(point.x, point.y, 3, 0, Math.PI * 2);
            this.ctx.fill();
        }
    }

    distance(p1, p2) {
        return Math.sqrt(Math.pow(p2.x - p1.x, 2) + Math.pow(p2.y - p1.y, 2));
    }

    /**
     * Configuration methods
     */
    setTrailEffect(effect) {
        this.config.trailEffect = effect;
    }

    setTrailLength(length) {
        this.config.trailLength = length;
    }

    setTrailIntensity(intensity) {
        this.config.trailIntensity = intensity;
    }

    setGlowAmount(amount) {
        this.config.glowAmount = amount;
    }

    setWritingSpeed(speed) {
        this.config.writingSpeed = speed;
    }

    setFontSize(size) {
        this.config.fontSize = size;
    }

    setStrokeWidth(width) {
        this.config.strokeWidth = width;
    }

    setStrokeStyle(style) {
        this.config.strokeStyle = style;
    }

    setPenTipStyle(style) {
        this.config.penTipStyle = style;
    }

    setDebugMode(enabled) {
        this.debugMode = enabled;
    }

    setShowPathDebugging(enabled) {
        this.showPathDebugging = enabled;
    }

    clear() {
        this.stopAnimation();
        this.permanentInk = [];
        this.particles = [];
        this.trailPoints = [];
        this.currentPath = null;
        this.currentProgress = 0;
        this.render();
    }
}

// Export for use in other modules
if (typeof module !== 'undefined' && module.exports) {
    module.exports = HandwritingTrailCanvas;
}
