/**
 * WebSocket client for Space Invaders game communication
 */

class WebSocketClient {
    constructor(url = 'ws://localhost:8765') {
        this.url = url;
        this.socket = null;
        this.connected = false;
        this.reconnectAttempts = 0;
        this.maxReconnectAttempts = 5;
        this.reconnectDelay = 1000; // Start with 1 second
        this.maxReconnectDelay = 30000; // Max 30 seconds
        
        // Event handlers
        this.onConnect = null;
        this.onDisconnect = null;
        this.onGameState = null;
        this.onHeatmapUpdate = null;
        this.onGameEvent = null;
        this.onError = null;
        
        // Message queue for when disconnected
        this.messageQueue = [];
        
        this.connect();
    }
    
    connect() {
        try {
            console.log(`Attempting to connect to ${this.url}`);
            this.socket = new WebSocket(this.url);
            
            this.socket.onopen = (event) => {
                console.log('WebSocket connected');
                this.connected = true;
                this.reconnectAttempts = 0;
                this.reconnectDelay = 1000;
                
                // Send any queued messages
                this.flushMessageQueue();
                
                if (this.onConnect) {
                    this.onConnect(event);
                }
            };
            
            this.socket.onclose = (event) => {
                console.log('WebSocket disconnected', event.code, event.reason);
                this.connected = false;
                
                if (this.onDisconnect) {
                    this.onDisconnect(event);
                }
                
                // Attempt to reconnect if not a clean close
                if (event.code !== 1000 && this.reconnectAttempts < this.maxReconnectAttempts) {
                    this.scheduleReconnect();
                }
            };
            
            this.socket.onerror = (event) => {
                console.error('WebSocket error:', event);
                
                if (this.onError) {
                    this.onError(event);
                }
            };
            
            this.socket.onmessage = (event) => {
                this.handleMessage(event.data);
            };
            
        } catch (error) {
            console.error('Failed to create WebSocket connection:', error);
            this.scheduleReconnect();
        }
    }
    
    scheduleReconnect() {
        if (this.reconnectAttempts >= this.maxReconnectAttempts) {
            console.error('Max reconnection attempts reached');
            return;
        }
        
        this.reconnectAttempts++;
        const delay = Math.min(this.reconnectDelay * Math.pow(2, this.reconnectAttempts - 1), this.maxReconnectDelay);
        
        console.log(`Scheduling reconnection attempt ${this.reconnectAttempts} in ${delay}ms`);
        
        setTimeout(() => {
            if (!this.connected) {
                this.connect();
            }
        }, delay);
    }
    
    handleMessage(data) {
        try {
            const message = JSON.parse(data);
            
            if (!message.type || !message.data) {
                console.warn('Invalid message format:', message);
                return;
            }
            
            switch (message.type) {
                case 'game_state':
                    if (this.onGameState) {
                        this.onGameState(message.data);
                    }
                    break;
                    
                case 'heatmap_update':
                    if (this.onHeatmapUpdate) {
                        this.onHeatmapUpdate(message.data);
                    }
                    break;
                    
                case 'game_event':
                    if (this.onGameEvent) {
                        this.onGameEvent(message.data);
                    }
                    break;
                    
                case 'error':
                    console.error('Server error:', message.data);
                    if (this.onError) {
                        this.onError(message.data);
                    }
                    break;
                    
                default:
                    console.warn('Unknown message type:', message.type);
            }
            
        } catch (error) {
            console.error('Error parsing message:', error, data);
        }
    }
    
    sendMessage(type, data) {
        const message = {
            type: type,
            timestamp: Date.now(),
            data: data
        };
        
        const messageStr = JSON.stringify(message);
        
        if (this.connected && this.socket.readyState === WebSocket.OPEN) {
            try {
                this.socket.send(messageStr);
            } catch (error) {
                console.error('Error sending message:', error);
                // Queue the message for later
                this.messageQueue.push(messageStr);
            }
        } else {
            // Queue the message for when we reconnect
            this.messageQueue.push(messageStr);
            console.log('Message queued (not connected):', type);
        }
    }
    
    sendInput(command, params = {}) {
        this.sendMessage('input', {
            command: command,
            ...params
        });
    }
    
    sendConnect() {
        this.sendMessage('connect', {
            client_type: 'web_browser',
            timestamp: Date.now()
        });
    }
    
    flushMessageQueue() {
        if (this.messageQueue.length === 0) return;
        
        console.log(`Sending ${this.messageQueue.length} queued messages`);
        
        while (this.messageQueue.length > 0) {
            const message = this.messageQueue.shift();
            try {
                this.socket.send(message);
            } catch (error) {
                console.error('Error sending queued message:', error);
                // Put it back at the front of the queue
                this.messageQueue.unshift(message);
                break;
            }
        }
    }
    
    disconnect() {
        if (this.socket) {
            this.socket.close(1000, 'Client disconnect');
        }
    }
    
    isConnected() {
        return this.connected && this.socket && this.socket.readyState === WebSocket.OPEN;
    }
    
    getConnectionState() {
        if (!this.socket) return 'disconnected';
        
        switch (this.socket.readyState) {
            case WebSocket.CONNECTING:
                return 'connecting';
            case WebSocket.OPEN:
                return 'connected';
            case WebSocket.CLOSING:
                return 'disconnecting';
            case WebSocket.CLOSED:
                return 'disconnected';
            default:
                return 'unknown';
        }
    }
    
    // Utility method to test connection
    ping() {
        if (this.isConnected()) {
            this.sendMessage('ping', { timestamp: Date.now() });
        }
    }
    
    // Method to handle connection status updates
    updateConnectionStatus(statusElement) {
        if (!statusElement) return;
        
        const state = this.getConnectionState();
        const statusText = statusElement.querySelector('.status-text');
        
        // Remove all status classes
        statusElement.classList.remove('connected', 'connecting', 'disconnected');
        
        // Add current status class
        statusElement.classList.add(state);
        
        // Update text
        if (statusText) {
            switch (state) {
                case 'connected':
                    statusText.textContent = 'Connected';
                    break;
                case 'connecting':
                    statusText.textContent = 'Connecting...';
                    break;
                case 'disconnecting':
                    statusText.textContent = 'Disconnecting...';
                    break;
                case 'disconnected':
                    if (this.reconnectAttempts > 0) {
                        statusText.textContent = `Reconnecting... (${this.reconnectAttempts}/${this.maxReconnectAttempts})`;
                    } else {
                        statusText.textContent = 'Disconnected';
                    }
                    break;
                default:
                    statusText.textContent = 'Unknown';
            }
        }
    }
}