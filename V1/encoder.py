import cv2
import numpy as np
from pathlib import Path

class VideoEncoder:
    """Encode du texte dans une vidéo en utilisant le code Morse"""
    
    # Dictionnaire du code Morse
    MORSE_CODE = {
        'A': '.-', 'B': '-...', 'C': '-.-.', 'D': '-..', 'E': '.', 'F': '..-.',
        'G': '--.', 'H': '....', 'I': '..', 'J': '.---', 'K': '-.-', 'L': '.-..',
        'M': '--', 'N': '-.', 'O': '---', 'P': '.--.', 'Q': '--.-', 'R': '.-.',
        'S': '...', 'T': '-', 'U': '..-', 'V': '...-', 'W': '.--', 'X': '-..-',
        'Y': '-.--', 'Z': '--..', '0': '-----', '1': '.----', '2': '..---',
        '3': '...--', '4': '....-', '5': '.....', '6': '-....', '7': '--...',
        '8': '---..', '9': '----.', ' ': '/'
    }
    
    def __init__(self, video_path, text_path, output_path, 
                 disc_radius=8, frames_per_dot=5, frames_per_dash=15, 
                 frames_per_gap=5, frame_rate=30, disc_color=(0, 0, 255)):
        """
        Initialise l'encodeur
        
        Args:
            video_path: Chemin vers la vidéo source
            text_path: Chemin vers le fichier texte à encoder
            output_path: Chemin de sortie pour la vidéo encodée
            disc_radius: Rayon des disques de codage (petit = 8)
            frames_per_dot: Nombre de frames pour un point
            frames_per_dash: Nombre de frames pour un tiret
            frames_per_gap: Nombre de frames entre symboles
            frame_rate: FPS de la vidéo
            disc_color: Couleur BGR des disques (défaut: rouge vif)
        """
        self.video_path = video_path
        self.text_path = text_path
        self.output_path = output_path
        self.disc_radius = disc_radius
        self.frames_per_dot = frames_per_dot
        self.frames_per_dash = frames_per_dash
        self.frames_per_gap = frames_per_gap
        self.frame_rate = frame_rate
        self.disc_color = disc_color
        
    def text_to_morse(self, text):
        """Convertit le texte en code Morse"""
        morse = []
        for char in text.upper():
            if char in self.MORSE_CODE:
                morse.append(self.MORSE_CODE[char])
            elif char == ' ':
                morse.append('/')
        return ' '.join(morse)
    
    def draw_disc(self, frame, x, y, visible):
        """Dessine un disque coloré si visible=True"""
        if visible:
            cv2.circle(frame, (x, y), self.disc_radius, self.disc_color, -1)
        return frame
    
    def encode_video(self):
        """Encode le texte dans la vidéo"""
        # Charger le texte
        with open(self.text_path, 'r', encoding='utf-8') as f:
            text = f.read().strip()
        
        # Convertir en Morse
        morse_code = self.text_to_morse(text)
        print(f"Texte à encoder: {text}")
        print(f"Code Morse: {morse_code}")
        
        # Créer une séquence de frames pour chaque symbole
        frame_sequence = []
        for char in morse_code:
            if char == '.':
                # Point: visible pendant frames_per_dot
                frame_sequence.extend([True] * self.frames_per_dot)
                frame_sequence.extend([False] * self.frames_per_gap)
            elif char == '-':
                # Tiret: visible pendant frames_per_dash
                frame_sequence.extend([True] * self.frames_per_dash)
                frame_sequence.extend([False] * self.frames_per_gap)
            elif char == ' ':
                # Espace entre lettres: gap plus long
                frame_sequence.extend([False] * (self.frames_per_gap * 2))
            elif char == '/':
                # Espace entre mots: gap encore plus long
                frame_sequence.extend([False] * (self.frames_per_gap * 4))
        
        print(f"Séquence totale: {len(frame_sequence)} frames de codage")
        
        # Ouvrir la vidéo
        cap = cv2.VideoCapture(self.video_path)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = int(cap.get(cv2.CAP_PROP_FPS))
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        # Créer le writer pour la vidéo de sortie
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(self.output_path, fourcc, fps, (width, height))
        
        # Positions des disques (plus proches du bord mais dans le cadre)
        margin = 25
        right_x = width - margin
        left_x = margin
        y_pos = height // 2
        
        frame_count = 0
        sequence_index = 0
        
        print(f"Encodage en cours...")
        
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break
            
            # Déterminer si on doit afficher les disques
            show_disc = False
            if sequence_index < len(frame_sequence):
                show_disc = frame_sequence[sequence_index]
                sequence_index += 1
            
            # Dessiner les disques si nécessaire
            if show_disc:
                frame = self.draw_disc(frame, right_x, y_pos, True)
                frame = self.draw_disc(frame, left_x, y_pos, True)
            
            out.write(frame)
            frame_count += 1
            
            # Afficher la progression
            if frame_count % 30 == 0:
                progress = (frame_count / total_frames) * 100
                print(f"Progression: {progress:.1f}%")
        
        cap.release()
        out.release()
        print(f"Encodage terminé! Vidéo sauvegardée: {self.output_path}")
        print(f"Total de frames encodées: {frame_count}")


def main():
    # Configuration
    VIDEO_INPUT = "input_video.mp4"  # Chemin vers votre vidéo
    TEXT_INPUT = "message.txt"        # Chemin vers votre texte
    VIDEO_OUTPUT = "encoded_video.mp4"
    
    # Créer un fichier texte exemple si nécessaire
    if not Path(TEXT_INPUT).exists():
        with open(TEXT_INPUT, 'w', encoding='utf-8') as f:
            f.write("LA PROGRAMMATION EST UNE FORME DART MODERNE QUI PERMET DE CREER DES SOLUTIONS INNOVANTES POUR RESOUDRE LES PROBLEMES COMPLEXES DU MONDE NUMERIQUE ACTUEL")
        print(f"Fichier {TEXT_INPUT} créé avec un message exemple")
    
    # Encoder la vidéo
    encoder = VideoEncoder(
        video_path=VIDEO_INPUT,
        text_path=TEXT_INPUT,
        output_path=VIDEO_OUTPUT,
        disc_radius=10,        # Disques légèrement plus grands pour visibilité
        frames_per_dot=5,      # Point: 5 frames
        frames_per_dash=15,    # Tiret: 15 frames
        frames_per_gap=5,      # Gap: 5 frames
        frame_rate=30,
        disc_color=(0, 0, 255) # Rouge vif (BGR)
    )
    
    encoder.encode_video()


if __name__ == "__main__":
    main()