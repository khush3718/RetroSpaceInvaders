/**
 * Audio manager for retro Space Invaders sound effects
 */

class AudioManager {
    constructor() {
        this.audioContext = null;
        this.sounds = {};
        this.enabled = true;
        this.volume = 0.5;

        this.initializeAudioContext();
        this.createRetroSounds();
    }

    initializeAudioContext() {
        try {
            // Create audio context
            this.audioContext = new (window.AudioContext || window.webkitAudioContext)();

            // Handle audio context state
            if (this.audioContext.state === 'suspended') {
                // Audio context needs user interaction to start
                document.addEventListener(
                    'click',
                    () => {
                        this.audioContext.resume();
                    },
                    { once: true }
                );
            }
        } catch (error) {
            console.warn('Web Audio API not supported:', error);
            this.enabled = false;
        }
    }

    createRetroSounds() {
        if (!this.audioContext) return;

        // Define sound parameters for retro-style effects
        this.soundDefinitions = {
            playerShoot: {
                type: 'noise',
                frequency: 800,
                duration: 0.1,
                volume: 0.3,
            },
            enemyShoot: {
                type: 'sine',
                frequency: 200,
                duration: 0.15,
                volume: 0.2,
            },
            invaderHit: {
                type: 'noise',
                frequency: 400,
                duration: 0.2,
                volume: 0.4,
            },
            playerHit: {
                type: 'noise',
                frequency: 150,
                duration: 0.5,
                volume: 0.6,
            },
            invaderMove: {
                type: 'square',
                frequency: 100,
                duration: 0.05,
                volume: 0.1,
            },
            levelComplete: {
                type: 'melody',
                notes: [523, 659, 784, 1047], // C, E, G, C
                duration: 0.3,
                volume: 0.4,
            },
            gameOver: {
                type: 'descending',
                startFreq: 400,
                endFreq: 100,
                duration: 1.0,
                volume: 0.5,
            },
        };
    }

    playSound(soundName, options = {}) {
        if (!this.enabled || !this.audioContext || !this.soundDefinitions[soundName]) {
            return;
        }

        const soundDef = { ...this.soundDefinitions[soundName], ...options };

        try {
            switch (soundDef.type) {
                case 'sine':
                case 'square':
                case 'sawtooth':
                case 'triangle':
                    this.playOscillatorSound(soundDef);
                    break;
                case 'noise':
                    this.playNoiseSound(soundDef);
                    break;
                case 'melody':
                    this.playMelody(soundDef);
                    break;
                case 'descending':
                    this.playDescendingSound(soundDef);
                    break;
                default:
                    break;
            }
        } catch (error) {
            console.warn('Error playing sound:', error);
        }
    }

    playOscillatorSound(soundDef) {
        const oscillator = this.audioContext.createOscillator();
        const gainNode = this.audioContext.createGain();

        // Configure oscillator
        oscillator.type = soundDef.type;
        oscillator.frequency.setValueAtTime(soundDef.frequency, this.audioContext.currentTime);

        // Configure gain (volume)
        gainNode.gain.setValueAtTime(0, this.audioContext.currentTime);
        gainNode.gain.linearRampToValueAtTime(
            soundDef.volume * this.volume,
            this.audioContext.currentTime + 0.01
        );
        gainNode.gain.exponentialRampToValueAtTime(
            0.001,
            this.audioContext.currentTime + soundDef.duration
        );

        // Connect nodes
        oscillator.connect(gainNode);
        gainNode.connect(this.audioContext.destination);

        // Start and stop
        oscillator.start(this.audioContext.currentTime);
        oscillator.stop(this.audioContext.currentTime + soundDef.duration);
    }

    playNoiseSound(soundDef) {
        const bufferSize = this.audioContext.sampleRate * soundDef.duration;
        const buffer = this.audioContext.createBuffer(1, bufferSize, this.audioContext.sampleRate);
        const data = buffer.getChannelData(0);

        // Generate noise
        for (let i = 0; i < bufferSize; i++) {
            data[i] = (Math.random() * 2 - 1) * soundDef.volume * this.volume;
        }

        // Apply frequency filtering for different noise types
        if (soundDef.frequency) {
            this.applySimpleFilter(data, soundDef.frequency);
        }

        const source = this.audioContext.createBufferSource();
        const gainNode = this.audioContext.createGain();

        source.buffer = buffer;

        // Envelope
        gainNode.gain.setValueAtTime(0, this.audioContext.currentTime);
        gainNode.gain.linearRampToValueAtTime(1, this.audioContext.currentTime + 0.01);
        gainNode.gain.exponentialRampToValueAtTime(
            0.001,
            this.audioContext.currentTime + soundDef.duration
        );

        source.connect(gainNode);
        gainNode.connect(this.audioContext.destination);

        source.start(this.audioContext.currentTime);
    }

    playMelody(soundDef) {
        soundDef.notes.forEach((frequency, index) => {
            const startTime = this.audioContext.currentTime + (index * soundDef.duration / soundDef.notes.length);
            const noteDuration = soundDef.duration / soundDef.notes.length;

            const oscillator = this.audioContext.createOscillator();
            const gainNode = this.audioContext.createGain();

            oscillator.type = 'sine';
            oscillator.frequency.setValueAtTime(frequency, startTime);

            gainNode.gain.setValueAtTime(0, startTime);
            gainNode.gain.linearRampToValueAtTime(
                soundDef.volume * this.volume,
                startTime + 0.01
            );
            gainNode.gain.exponentialRampToValueAtTime(0.001, startTime + noteDuration);

            oscillator.connect(gainNode);
            gainNode.connect(this.audioContext.destination);

            oscillator.start(startTime);
            oscillator.stop(startTime + noteDuration);
        });
    }

    playDescendingSound(soundDef) {
        const oscillator = this.audioContext.createOscillator();
        const gainNode = this.audioContext.createGain();

        oscillator.type = 'sine';
        oscillator.frequency.setValueAtTime(soundDef.startFreq, this.audioContext.currentTime);
        oscillator.frequency.exponentialRampToValueAtTime(
            soundDef.endFreq,
            this.audioContext.currentTime + soundDef.duration
        );

        gainNode.gain.setValueAtTime(0, this.audioContext.currentTime);
        gainNode.gain.linearRampToValueAtTime(
            soundDef.volume * this.volume,
            this.audioContext.currentTime + 0.01
        );
        gainNode.gain.exponentialRampToValueAtTime(
            0.001,
            this.audioContext.currentTime + soundDef.duration
        );

        oscillator.connect(gainNode);
        gainNode.connect(this.audioContext.destination);

        oscillator.start(this.audioContext.currentTime);
        oscillator.stop(this.audioContext.currentTime + soundDef.duration);
    }

    applySimpleFilter(data, frequency) {
        // Simple high-pass filter effect based on frequency
        const filterStrength = Math.min(frequency / 1000, 1);

        for (let i = 1; i < data.length; i++) {
            data[i] = data[i] * filterStrength + data[i - 1] * (1 - filterStrength);
        }
    }

    // Convenience methods for common game sounds
    playerShoot() {
        this.playSound('playerShoot');
    }

    enemyShoot() {
        this.playSound('enemyShoot');
    }

    invaderHit() {
        this.playSound('invaderHit');
    }

    playerHit() {
        this.playSound('playerHit');
    }

    invaderMove() {
        this.playSound('invaderMove');
    }

    levelComplete() {
        this.playSound('levelComplete');
    }

    gameOver() {
        this.playSound('gameOver');
    }

    // Volume control
    setVolume(volume) {
        this.volume = Math.max(0, Math.min(1, volume));
    }

    getVolume() {
        return this.volume;
    }

    // Enable/disable audio
    setEnabled(enabled) {
        this.enabled = enabled;
    }

    isEnabled() {
        return this.enabled && !!this.audioContext;
    }

    // Test all sounds (for debugging)
    testAllSounds() {
        const sounds = Object.keys(this.soundDefinitions);
        let index = 0;

        const playNext = () => {
            if (index < sounds.length) {
                console.log(`Playing: ${sounds[index]}`);
                this.playSound(sounds[index]);
                index++;
                setTimeout(playNext, 1000);
            }
        };

        playNext();
    }

    // Cleanup
    destroy() {
        if (this.audioContext) {
            this.audioContext.close();
        }
    }
}