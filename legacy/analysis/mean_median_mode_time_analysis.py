#mean median and mode with time taken for each trial
import matplotlib.pyplot as plt
import statistics
from analysis.trial_data import load_trials

trial_data = load_trials()
trials = [trial for trial, _, _ in trial_data]
time_taken = [seconds for _, _, seconds in trial_data]

# Calculate mean, median, and mode
mean_time = statistics.mean(time_taken)
median_time = statistics.median(time_taken)
mode_time = statistics.mode(time_taken)

# Plotting the graph
plt.figure(figsize=(10, 6))
plt.scatter(trials, time_taken, color='blue', label='Time Taken')
plt.axhline(mean_time, color='red', linestyle='--', label=f'Mean: {mean_time:.2f} sec')
plt.axhline(median_time, color='green', linestyle='--', label=f'Median: {median_time:.2f} sec')
plt.axhline(mode_time, color='orange', linestyle='--', label=f'Mode: {mode_time:.2f} sec')
plt.title('Scores Over Time for Each Trial')
plt.xlabel('Trial Number')
plt.ylabel('Time Taken (seconds)')
plt.legend()
plt.grid(True)
plt.show()
