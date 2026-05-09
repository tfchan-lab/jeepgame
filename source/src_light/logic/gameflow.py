# logic/gameflow.py

from OpenGL.GL import *
from OpenGL.GLUT import *
import time, datetime, csv
import state
import utils.text as text

def game_over():
    """Called when player fails. Displays 'Game Over' screen."""
    state.final_score = state.score - 6
    print("Game completed!")
    glutHideWindow()
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGBA | GLUT_DEPTH)
    glutInitWindowSize(200, 200)
    glutInitWindowPosition(600, 100)
    over_win = glutCreateWindow("Game Over!")
    glutDisplayFunc(over_screen)
    glutMainLoop()

def game_success():
    """Called when player reaches end of track. Displays 'Success' screen."""
    state.final_score = state.score - 6
    print("Game success!")
    glutHideWindow()
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGBA | GLUT_DEPTH)
    glutInitWindowSize(200, 200)
    glutInitWindowPosition(600, 100)
    over_win = glutCreateWindow("Complete!")
    glutDisplayFunc(win_screen)
    glutMainLoop()

def record_game():
    """Records timestamp and final score to CSV."""
    with open('results.csv', 'wt') as csvfile:
        writer = csv.writer(csvfile, delimiter=',', quotechar='|', quoting=csv.QUOTE_MINIMAL)
        timestamp = time.time()
        formatted = datetime.datetime.fromtimestamp(timestamp).strftime('%Y-%m-%d %H:%M:%S')
        print(formatted)
        writer.writerow([formatted, state.final_score])

# ──────────────── End Screens ────────────────

def win_screen():
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glColor3f(0.0, 1.0, 0.0)
    text.draw_text_bitmap("Completed Trial!", -0.6, 0.85)
    text.draw_text_bitmap("Your score is:", -1.0, 0.0)
    glColor3f(1.0, 1.0, 1.0)
    text.draw_text_bitmap(str(state.final_score), -1.0, -0.15)
    glutSwapBuffers()

def over_screen():
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glColor3f(1.0, 0.0, 1.0)
    text.draw_text_bitmap("Incomplete Trial", -0.6, 0.85)
    glColor3f(0.0, 1.0, 0.0)
    text.draw_text_bitmap("Because you...", -1.0, 0.5)
    glColor3f(1.0, 1.0, 1.0)
    text.draw_text_bitmap(state.over_reason, -1.0, 0.35)
    glColor3f(0.0, 1.0, 0.0)
    text.draw_text_bitmap("Your score stopped at:", -1.0, 0.0)
    glColor3f(1.0, 1.0, 1.0)
    text.draw_text_bitmap(str(state.final_score), -1.0, -0.15)
    glutSwapBuffers()