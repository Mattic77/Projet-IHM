import cv2
import numpy as np
import requests
from collections import deque

class VideoDecoderLive:
    """Décode le texte depuis une vidéo encodée en Morse avec affichage en direct"""
    
    # Dictionnaire inverse du code Morse
    MORSE_TO_TEXT = {
        '.-': 'A', '-...': 'B', '-.-.': 'C', '-..': 'D', '.': 'E', '..-.': 'F',
        '--.': 'G', '....': 'H', '..': 'I', '.---': 'J', '-.-': 'K', '.-..': 'L',
        '--': 'M', '-.': 'N', '---': 'O', '.--.': 'P', '--.-': 'Q', '.-.': 'R',
        '...': 'S', '-': 'T', '..-': 'U', '...-': 'V', '.--': 'W', '-..-': 'X',
        '-.--': 'Y', '--..': 'Z', '-----': '0', '.----': '1', '..---': '2',
        '...--': '3', '....-': '4', '.....': '5', '-....': '6', '--...': '7',
        '---..': '8', '----.': '9', '/': ' '
    }
    
    def __init__(self, video_path, disc_radius=10, disc_color=(0, 0, 255),
                 detection_margin=5):
        """
        Initialise le décodeur
        
        Args:
            video_path: Chemin vers la vidéo encodée
            disc_radius: Rayon des disques à détecter (doit correspondre à l'encodeur)
            disc_color: Couleur BGR des disques (défaut: rouge)
            detection_margin: Marge autour du disque pour la détection
        """
        self.video_path = video_path
        self.disc_radius = disc_radius
        self.disc_color = disc_color
        self.detection_margin = detection_margin
        
    def detect_disc(self, frame, x, y):
        """
        Détecte si un disque coloré est présent à la position (x, y)
        en utilisant la détection de couleur
        
        Returns:
            bool: True si un disque est détecté
        """
        # Extraire la région d'intérêt
        x1 = max(0, x - self.disc_radius - self.detection_margin)
        x2 = min(frame.shape[1], x + self.disc_radius + self.detection_margin)
        y1 = max(0, y - self.disc_radius - self.detection_margin)
        y2 = min(frame.shape[0], y + self.disc_radius + self.detection_margin)
        
        roi = frame[y1:y2, x1:x2]
        
        if roi.size == 0:
            return False
        
        # Convertir en HSV pour une meilleure détection de couleur
        hsv_roi = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
        
        # Définir les plages de couleur selon disc_color
        # Pour le rouge (BGR = 0, 0, 255)
        if self.disc_color == (0, 0, 255):
            # Le rouge en HSV a deux plages (0-10 et 170-180)
            lower_red1 = np.array([0, 100, 100])
            upper_red1 = np.array([10, 255, 255])
            lower_red2 = np.array([170, 100, 100])
            upper_red2 = np.array([180, 255, 255])
            
            mask1 = cv2.inRange(hsv_roi, lower_red1, upper_red1)
            mask2 = cv2.inRange(hsv_roi, lower_red2, upper_red2)
            mask = cv2.bitwise_or(mask1, mask2)
        # Pour le vert (BGR = 0, 255, 0)
        elif self.disc_color == (0, 255, 0):
            lower_green = np.array([40, 100, 100])
            upper_green = np.array([80, 255, 255])
            mask = cv2.inRange(hsv_roi, lower_green, upper_green)
        # Pour le bleu (BGR = 255, 0, 0)
        elif self.disc_color == (255, 0, 0):
            lower_blue = np.array([100, 100, 100])
            upper_blue = np.array([130, 255, 255])
            mask = cv2.inRange(hsv_roi, lower_blue, upper_blue)
        else:
            # Fallback: détection par luminosité
            gray_roi = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
            return np.mean(gray_roi) > 180
        
        # Calculer le pourcentage de pixels correspondant à la couleur
        color_percentage = (np.sum(mask > 0) / mask.size) * 100
        
        # Seuil de détection: au moins 15% de pixels de la couleur cible
        return color_percentage > 15
    
    def morse_to_text(self, morse_code):
        """Convertit le code Morse en texte"""
        if not morse_code.strip():
            return ""
            
        words = morse_code.split(' / ')
        result = []
        
        for word in words:
            letters = word.split(' ')
            decoded_word = ''
            for letter in letters:
                if letter in self.MORSE_TO_TEXT:
                    decoded_word += self.MORSE_TO_TEXT[letter]
                elif letter == '':
                    continue
            if decoded_word:
                result.append(decoded_word)
        
        return ' '.join(result)
    
    def draw_overlay(self, frame, decoded_text, morse_code, current_signal, 
                    right_detected, left_detected):
        """
        Dessine l'overlay d'information sur la frame
        
        Args:
            frame: Image à modifier
            decoded_text: Texte décodé jusqu'à présent
            morse_code: Code Morse actuel
            current_signal: Signal actuel détecté
            right_detected: État du disque droit
            left_detected: État du disque gauche
        """
        height, width = frame.shape[:2]
        
        # Créer un overlay semi-transparent en haut
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, 0), (width, 200), (0, 0, 0), -1)
        frame = cv2.addWeighted(overlay, 0.7, frame, 0.3, 0)
        
        # Titre
        cv2.putText(frame, "DECODAGE MORSE EN DIRECT", (20, 40),
                   cv2.FONT_HERSHEY_DUPLEX, 1.2, (0, 255, 255), 2)
        
        # Texte décodé
        cv2.putText(frame, "Texte decode:", (20, 80),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        # Découper le texte si trop long
        max_chars = 45
        if len(decoded_text) > max_chars:
            display_text = "..." + decoded_text[-(max_chars-3):]
        else:
            display_text = decoded_text
            
        cv2.putText(frame, display_text, (20, 115),
                   cv2.FONT_HERSHEY_DUPLEX, 1.0, (0, 255, 0), 2)
        
        # Code Morse
        cv2.putText(frame, "Morse:", (20, 150),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
        
        # Afficher les derniers caractères du code Morse
        morse_display = morse_code[-60:] if len(morse_code) > 60 else morse_code
        cv2.putText(frame, morse_display, (100, 150),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 255), 1)
        
        # État des détecteurs
        status_y = 180
        cv2.putText(frame, "Detection:", (20, status_y),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        # Indicateur gauche
        left_color = (0, 255, 0) if left_detected else (100, 100, 100)
        cv2.circle(frame, (150, status_y - 5), 8, left_color, -1)
        cv2.putText(frame, "G", (165, status_y),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        # Indicateur droit
        right_color = (0, 255, 0) if right_detected else (100, 100, 100)
        cv2.circle(frame, (200, status_y - 5), 8, right_color, -1)
        cv2.putText(frame, "D", (215, status_y),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        # Indicateur de cohérence
        coherent = right_detected == left_detected
        coherence_text = "OK" if coherent else "ERREUR"
        coherence_color = (0, 255, 0) if coherent else (0, 0, 255)
        cv2.putText(frame, coherence_text, (250, status_y),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, coherence_color, 2)
        
        # Instructions
        cv2.putText(frame, "Appuyez sur 'Q' pour quitter | 'ESPACE' pour pause", 
                   (20, height - 20),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
        
        return frame
    
    def signals_to_morse_incremental(self, signals_buffer):
        """
        Convertit les signaux en code Morse de manière incrémentale
        
        Args:
            signals_buffer: Buffer des derniers signaux
            
        Returns:
            tuple: (morse_code, new_char_detected)
        """
        if len(signals_buffer) < 5:
            return "", False
        
        # Analyser le pattern récent
        signals = list(signals_buffer)
        morse = []
        
        i = 0
        while i < len(signals):
            if signals[i] == 1:
                # Compter la durée du signal
                duration = 0
                while i < len(signals) and signals[i] == 1:
                    duration += 1
                    i += 1
                
                # Point ou tiret
                if duration < 10:
                    return '.', True
                else:
                    return '-', True
            else:
                # Compter le silence
                silence = 0
                while i < len(signals) and signals[i] == 0:
                    silence += 1
                    i += 1
                
                if silence > 20:
                    return ' / ', True  # Séparation de mots
                elif silence > 5:
                    return ' ', True  # Séparation de lettres
        
        return "", False
    
    def decode_video_live(self, playback_speed=1.0):
        """
        Décode la vidéo avec affichage en direct
        
        Args:
            playback_speed: Vitesse de lecture (1.0 = normale)
            
        Returns:
            str: Texte décodé complet
        """
        cap = cv2.VideoCapture(self.video_path)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = int(cap.get(cv2.CAP_PROP_FPS))
        
        # Positions des disques (doivent correspondre à l'encodeur)
        margin = 25
        right_x = width - margin
        left_x = margin
        y_pos = height // 2
        
        print("🎬 Décodage en direct - Fenêtre vidéo ouverte")
        print("   Appuyez sur 'Q' pour quitter")
        print("   Appuyez sur 'ESPACE' pour pause/lecture\n")
        
        morse_signals = []
        decoded_text = ""
        frame_count = 0
        paused = False
        
        # Variables pour le décodage Morse
        current_morse = ""
        in_signal = False
        signal_start = 0
        last_signal_end = 0
        
        # Délai entre frames (ms)
        delay = int((1000 / fps) / playback_speed)
        
        while cap.isOpened():
            if not paused:
                ret, frame = cap.read()
                if not ret:
                    break
                
                # Détecter les disques
                right_detected = self.detect_disc(frame, right_x, y_pos)
                left_detected = self.detect_disc(frame, left_x, y_pos)
                
                # Signal cohérent (les deux côtés doivent être identiques)
                signal_detected = right_detected and left_detected
                morse_signals.append(1 if signal_detected else 0)
                
                # Décodage en temps réel
                if signal_detected:
                    if not in_signal:
                        # Début d'un nouveau signal
                        in_signal = True
                        signal_start = frame_count
                        
                        # Vérifier le gap depuis le dernier signal
                        if last_signal_end > 0:
                            gap = signal_start - last_signal_end
                            # Ajuster les seuils selon les paramètres d'encodage
                            # frames_per_gap = 5, donc:
                            # - Entre symboles d'une lettre: ~5 frames
                            # - Entre lettres: ~10 frames (frames_per_gap * 2)
                            # - Entre mots: ~20 frames (frames_per_gap * 4)
                            if gap > 15:  # Plus de 15 frames = nouveau mot
                                current_morse += " / "
                            elif gap > 7:  # Plus de 7 frames = nouvelle lettre
                                current_morse += " "
                else:
                    if in_signal:
                        # Fin du signal
                        in_signal = False
                        signal_duration = frame_count - signal_start
                        last_signal_end = frame_count
                        
                        # Déterminer si c'est un point ou un tiret
                        # frames_per_dot = 5, frames_per_dash = 15
                        # Seuil à ~10 frames
                        if signal_duration <= 10:
                            current_morse += "."
                        else:
                            current_morse += "-"
                        
                        # Tenter de décoder le texte après chaque ajout
                        try:
                            decoded_text = self.morse_to_text(current_morse)
                        except:
                            pass
                
                current_signal = 1 if signal_detected else 0
                frame_count += 1
            else:
                # Mode pause - garder la dernière frame
                right_detected = False
                left_detected = False
                current_signal = 0
            
            # Dessiner l'overlay
            display_frame = self.draw_overlay(
                frame.copy(), 
                decoded_text, 
                current_morse, 
                current_signal,
                right_detected,
                left_detected
            )
            
            # Afficher la frame
            cv2.imshow('Decodage Morse - Live', display_frame)
            
            # Gestion des touches
            key = cv2.waitKey(delay) & 0xFF
            if key == ord('q') or key == ord('Q'):
                print("\n❌ Arrêt demandé par l'utilisateur")
                break
            elif key == ord(' '):
                paused = not paused
                status = "⏸️  PAUSE" if paused else "▶️  LECTURE"
                print(f"\n{status}")
        
        cap.release()
        cv2.destroyAllWindows()
        
        print(f"\n{'='*60}")
        print(f"✅ DECODAGE TERMINE")
        print(f"{'='*60}")
        print(f"Code Morse détecté: {current_morse}")
        print(f"Texte décodé: {decoded_text}")
        print(f"{'='*60}\n")
        
        return decoded_text


def main():
    # Configuration
    VIDEO_INPUT = "encoded_video.mp4"
    
    print("🚀 Démarrage du décodeur vidéo en direct...\n")
    
    # Créer le décodeur
    decoder = VideoDecoderLive(
        video_path=VIDEO_INPUT,
        disc_radius=10,         # Même taille que l'encodeur
        disc_color=(0, 0, 255)  # Rouge vif (BGR)
    )
    
    # Décoder avec affichage en direct
    decoded_text = decoder.decode_video_live(playback_speed=1.0)
    
    # Sauvegarder le résultat
    with open("decoded_message.txt", 'w', encoding='utf-8') as f:
        f.write(decoded_text)
    
    print(f"💾 Texte sauvegardé dans: decoded_message.txt")


if __name__ == "__main__":
    main()